# Charlotte community-area naming pass (2026-12-27)

The Metro Economic Atlas divides the Charlotte metro (Charlotte-Concord-Gastonia, NC-SC: Mecklenburg, Cabarrus, Gaston,
Iredell, Lincoln, Rowan, Union and Anson counties in North Carolina; York, Lancaster and Chester counties in South
Carolina) into community areas of roughly 8,000-35,000 residents. Many carry mechanical names: Charlotte's planning-ring
labels ("South Middle (Northwest, Southwest)", "West Middle (Central, Northeast)", "Southwest Outer (South)", "North
Inner", "East Middle & Outer (West)"), compass suffixes in brackets ("Black Horse Run (Central)", "Unity (Southeast)",
"Faith (Central)", "Westport (North)", "Kyles Crossroads (Northwest)"), compass prefixes ("Far West Kannapolis",
"Northwest Rock Hill (East)") or doubled lists ("Wingate & Fairview & Unionville", "North Lake Wylie & South Lake
Wylie"), and some small crossroads stand for large rural areas ("Reepsville", "Goodsonville", "Roughedge", "Olin").
In Charlotte use its recognised neighbourhoods and areas (e.g. Uptown, First Ward, Fourth Ward, South End, Dilworth,
Myers Park, Eastover, Elizabeth, Plaza Midwood, NoDa, Villa Heights, Belmont, Optimist Park, Wesley Heights, Biddleville,
West End, Enderly Park, Seversville, Smallwood, Camp Greene, Ashley Park, Wilmore, Sedgefield, Madison Park, Montford,
Montclaire, Starmount, Sharon Woods, SouthPark, Foxcroft, Quail Hollow, Ballantyne, Piper Glen, Providence, Raintree,
Arboretum, Stonehaven, Cotswold, Grier Heights, Oakhurst, Windsor Park, Eastland, Hickory Grove, Sheffield Park,
Shannon Park, Newell, University City, Highland Creek, Mallard Creek, Hidden Valley, Derita, Prosperity Village, Coulwood,
Oakdale, Mountain Island, Paw Creek, Thomasboro, Hoskins, Beatties Ford, Lincoln Heights, Sugar Creek, Steele Creek,
Berewick, Shopton, Westinghouse, Yorkmount, Arrowood, Nations Ford, Sterling, Olde Whitehall, Wedgewood, Reedy Creek,
Idlewild). Elsewhere use towns, CDPs and recognised areas (e.g. Indian Land, Lake Wylie, Tega Cay, Baxter Village,
Riverview, Newport, India Hook, Catawba, Fort Lawn, Great Falls, Richburg, Heath Springs, Kershaw, Clover, McConnells,
Hickory Grove, Sharon, Lowrys, Waxhaw, Mineral Springs, Wesley Chapel, Weddington, Marvin, Lake Park, Hemby Bridge,
Wingate, Marshville, Unionville, Fairview, Peachland, Polkton, Lilesville, Morven, Ansonville, Midland, Mount Pleasant,
Locust, Rockwell, Gold Hill, Granite Quarry, Cleveland, Mount Ulla, Davidson, Troutman, Harmony, Love Valley, Stony
Point, Union Grove, Denver, Iron Station, Crouse, Vale, Alexis, Stanley, High Shoals, Kings Mountain (Gaston part),
Crowders Mountain, McAdenville, Ranlo, Lowell, Dallas).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Charlotte Douglas Airport",
   "Brown Creek Correctional Institution").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.

Charlotte notes: the planning rings (Inner, Middle, Outer) are statistical labels, not names residents use: replace
them with neighbourhood names. Lake Wylie, Lake Norman and Mountain Island are shared names; use a town or neighbourhood
with them so each name stays unique. Several rural areas are townships: name them for their largest towns, not a
crossroads.
