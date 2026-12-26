# Denver community-area naming pass (2026-12-25)

The Metro Economic Atlas divides the Denver metro (Denver-Aurora-Centennial, CO: Denver, Adams, Arapahoe, Jefferson,
Douglas, Broomfield, Elbert, Park, Clear Creek and Gilpin counties) into community areas of roughly 8,000-35,000
residents. Many carry mechanical names: compass suffixes in brackets ("Aurora Highlands (East)", "Summer Valley & Seven
Hills (Central)", "Hampden, Goldsmith & Kennedy (West)", "Kiowa (Southwest)"), compass prefixes ("Far East Centennial",
"South Westminster") or colon qualifiers ("South Thornton: Quimby", "East Lakewood: Applewood Glen"). The City and County
of Denver's areas follow its official statistical neighbourhoods (e.g. Five Points, Whittier, Cole, Clayton, Skyland,
City Park, Cheesman Park, Speer, Baker, Platt Park, Rosedale, Overland, Ruby Hill, Athmar Park, Barnum, Villa Park, Sloan
Lake, West Highland, Berkeley, Regis, Chaffee Park, Sunnyside, Globeville, Elyria-Swansea, Stapleton/Central Park,
Montbello, Gateway-Green Valley Ranch, Hampden, Goldsmith, Kennedy, Indian Creek, Southmoor Park, Bear Valley, Fort
Logan, Marston, Harvey Park). Aurora's areas follow its city neighbourhood names (e.g. Hoffman Heights, Del Mar Parkway,
Original Aurora, Fitzsimons/Anschutz, Utah Park, Heather Ridge, Meadowood, Tollgate, Saddle Rock, Southshore, Murphy
Creek, Seven Hills, Smoky Hill, Piney Creek). Elsewhere use recognised neighbourhoods, CDPs and planned communities
(e.g. Highlands Ranch, Ken Caryl, Columbine, Dakota Ridge, Applewood, Belmar, Green Mountain, Bear Creek, Lakewood's
Belmar and Union Square, Thornton's Eastlake and Riverdale, Westminster's Hyland Hills and Countryside, Northglenn,
Brighton, Reunion, Castle Pines, Crystal Valley, The Meadows, Parker's Stroh Ranch and Pinery, Elizabeth, Kiowa,
Elbert, Conifer, Bailey, Idaho Springs, Black Hawk, Central City).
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
   area spans both. Never more than two names. A hyphenated official name ("Gateway-Green Valley Ranch", "Elyria-Swansea") counts as one name.
3. When a city or neighbourhood is split into several areas and no distinct recognised names exist for the parts,
   qualify it with a landmark, park, avenue, college or station in parentheses instead of a compass point. Use a
   compass word only as a last resort, and then a single one.
4. No two areas in the whole metro may share a name (check `all_names.txt` for names outside your brief); within your
   brief make every proposed name unique.
5. At most 40 characters. Use the usual local spelling and capitalisation.
6. Never name an area by ethnicity, race, religion or politics (an established neighbourhood name such as "Little
   Saigon" is acceptable only as the established name it is; do not introduce new ones).
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Denver International Airport",
   "Rocky Mountain Arsenal Wildlife Refuge").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.
