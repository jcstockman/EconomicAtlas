# Seattle community-area naming pass (2026-12-24)

The Metro Economic Atlas divides the Seattle metro (Seattle-Tacoma-Bellevue, WA: King, Snohomish and Pierce counties)
into community areas of roughly 8,000-35,000 residents. Some carry mechanical names: compass suffixes in brackets
("Cascade/Eastlake (Northeast)", "Leber (Northwest)", "Roxhill/Westwood & High Point (Northwest, ...)") or bare
city names with a compass ("Seattle (North)"). Seattle's areas mostly follow the city's Community Reporting Areas
(slash names such as "Ravenna/Bryant" are those areas' official names); Tacoma's follow its neighbourhood council
districts. Elsewhere use recognised neighbourhoods, CDPs, subdivisions and named areas (e.g. Bellevue's Crossroads,
Factoria and Somerset; Kirkland's Juanita, Totem Lake and Houghton; Redmond's Education Hill and Overlake; Renton's
Highlands and Kennydale; Kent's East Hill and Panther Lake; Federal Way's Twin Lakes; Everett's Silver Lake and
Lowell; Tacoma's Hilltop, Stadium District, Proctor and McKinley; Lakewood's Tillicum; Puyallup's South Hill).
The owner wants names that residents would recognise.

Your brief (`brief_<group>.txt`) has one line per community area:
`id | current name | county | sub-district | pop | kind | point lat,lon | bbox | places | official | touching`.
"places" gives the city or CDP shares; "official" names an official neighbourhood set the area follows, when any
(e.g. Seattle Community Reporting Areas); "touching" lists the current names of areas that touch it. Use the point and
bbox to place each area on the street grid. You may use web search to check neighbourhood boundaries (city
neighbourhood maps, CDP and planned-community names, local usage); do not fill in forms or log in anywhere.
`all_names.txt` lists every community area name in the metro.

Write `names_<group>.csv` (UTF-8, header exactly):
`id,current,proposed,confidence,check,reason`

Rules
1. Every id in your brief gets exactly one row. `proposed` may equal `current` when it is already good: a real place
   or neighbourhood name, even one that starts with a compass word ("West Seattle", "North Bend", "South Hill").
2. Prefer one recognised neighbourhood, CDP, tract or planned-community name (e.g. "Hilltop", "Proctor", "Juanita",
   "Totem Lake", "Education Hill", "Panther Lake", "Silver Lake", "Tillicum"). Two names joined with " & " are fine when the
   area spans both. Never more than two names. A Seattle slash name counts as one name.
3. When a city or neighbourhood is split into several areas and no distinct recognised names exist for the parts,
   qualify it with a landmark, park, avenue, college or station in parentheses instead of a compass point, e.g.
   "Graham (Frederickson)", "Lakewood (Clover Park)". Use a compass word only as a last resort, and then a single one.
4. No two areas in the whole Seattle metro may share a name (check `all_names.txt` for names outside your brief);
   within your brief make every proposed name unique.
5. At most 40 characters. Use the usual local spelling and capitalisation; "Mt." as Seattle writes it for Mount Baker.
6. Never name an area by ethnicity, race, religion or politics (an established neighbourhood name such as
   "Chinatown-International District" is acceptable only as the established name it is; do not introduce new ones).
7. Special land-use areas (parks, airports, bases, ports; kind "special") keep a plain place name ("Seattle-Tacoma
   International Airport", "Joint Base Lewis-McChord", "Port of Tacoma").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.
