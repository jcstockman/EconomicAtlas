# Austin community-area naming pass (2026-12-28)

The Metro Economic Atlas divides the Austin metro (Austin-Round Rock-San Marcos, TX: Travis, Williamson, Hays, Bastrop
and Caldwell counties) into community areas of roughly 8,000-35,000 residents. Many carry mechanical names: compass
suffixes in brackets ("Georgetown (Northwest)", "Far North Austin (Southwest)", "Austin: Elroy (Northeast)"), compass
prefixes ("Northwest Georgetown", "Far East Williamson", "Southwest Austin") or labels such as "Jinks Branch (West)".
In the city of Austin use its recognised neighbourhoods and planning areas (e.g. Downtown, Rainey Street, Clarksville,
Old West Austin, Tarrytown, Bryker Woods, Pemberton Heights, Hyde Park, North University, West Campus, Rosedale,
Allandale, Crestview, Brentwood, North Loop, Wooten, Windsor Park, Mueller, Cherrywood, East Cesar Chavez, Holly,
Govalle, Johnston Terrace, Rosewood, Chestnut, MLK, Montopolis, East Riverside, Riverside, Travis Heights, Bouldin
Creek, Zilker, Barton Hills, South Lamar, Galindo, St. Elmo, South Congress, Sweetbriar, Franklin Park, Dove Springs,
Onion Creek, Southpark Meadows, Slaughter Creek, Circle C Ranch, Shady Hollow, Manchaca, Oak Hill, Westgate, Garrison
Park, Cherry Creek, Sunset Valley, Northwest Hills, Great Hills, Jollyville, Anderson Mill, Pond Springs, Wells Branch,
The Domain, North Burnet, Gateway, Coronado Hills, Georgian Acres, St. Johns, Rundberg, Heritage Hills, Walnut Creek,
Harris Branch, Colony Park, Hornsby Bend, Del Valle, Elroy, Pilot Knob). Elsewhere use cities, CDPs and recognised
master-planned communities (e.g. Round Rock, Brushy Creek, Teravista, Paloma Lake, Pflugerville, Hutto, Taylor,
Georgetown, Sun City, Wolf Ranch, Berry Creek, Serenada, Jarrell, Sonterra, Florence, Liberty Hill, Santa Rita Ranch,
Leander, Crystal Falls, Travisso, Cedar Park, Avery Ranch, Lakeway, Bee Cave, Lago Vista, Jonestown, Spicewood,
Steiner Ranch, Four Points, Rollingwood, West Lake Hills, Lost Creek, Barton Creek, Dripping Springs, Wimberley, Buda,
Kyle, Plum Creek, San Marcos, Manor, Elgin, Bastrop, Cedar Creek, Smithville, Lockhart, Luling).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Austin-Bergstrom International Airport",
   "Camp Mabry").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.

Austin notes: Georgetown, Far North Austin, Elroy and Pond Springs are split several ways: use recognised
subdivisions or master-planned communities (Sun City, Wolf Ranch, Berry Creek, Teravista, Avery Ranch...) or a road or
landmark in parentheses, not a compass point. "Austin:" prefixes mark parts of the city of Austin; drop the prefix when
the neighbourhood name alone is clear and unique.
