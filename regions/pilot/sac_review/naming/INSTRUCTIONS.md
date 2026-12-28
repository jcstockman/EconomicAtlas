# Sacramento community-area naming pass (2026-12-28)

The Metro Economic Atlas divides the Sacramento metro (Sacramento-Roseville-Folsom, CA: Sacramento, Placer, El Dorado
and Yolo counties) into community areas of roughly 8,000-35,000 residents. Many carry mechanical names: compass
suffixes in brackets ("Florin (Northwest)", "Rescue (South)", "Pollock Pines (North)", "Auburn Lake Trails (East)",
"West Rancho Cordova (Southwest)"), compass prefixes ("North Rancho Cordova", "Southwest Vineyard") or labels in
slashes ("Fruitridge/Broadway (Northwest)"). In the city of Sacramento use its recognised neighbourhoods (e.g. Downtown,
Midtown, Old Sacramento, Alkali Flat, Mansion Flats, Boulevard Park, Marshall School, New Era Park, Poverty Ridge, Newton
Booth, Southside Park, Richmond Grove, Land Park, Curtis Park, Hollywood Park, Little Pocket, Pocket, Greenhaven,
South Land Park, Oak Park, Tahoe Park, Elmhurst, East Sacramento, McKinley Park, River Park, Campus Commons, College
Greens, Colonial Heights, Avondale, Glen Elder, Lemon Hill, Fruitridge Manor, Meadowview, Valley Hi, North Laguna, Parkway,
Florin, Woodbine, Del Paso Heights, Robla, Hagginwood, Woodlake, Gardenland, Northgate, South Natomas, North Natomas,
Natomas Park, Westlake, Regency Park, Gateway Park, Arena, Swanston). Elsewhere use cities, CDPs and recognised areas
(e.g. Arden-Arcade, Arden Park, Sierra Oaks, Carmichael, Fair Oaks, Orangevale, Citrus Heights, Foothill Farms, North
Highlands, Antelope, Rio Linda, Elverta, McClellan Park, Rancho Cordova, Rosemont, La Riviera, Gold River, Mather, Anatolia,
Sunridge, Vineyard, Laguna, Laguna West, East Franklin, Wilton, Galt, Herald, Rancho Murieta, Folsom, Empire Ranch,
Willow Springs, El Dorado Hills, Serrano, Cameron Park, Shingle Springs, Rescue, Cool, Pilot Hill, Coloma, Lotus,
Georgetown, Garden Valley, Placerville, Diamond Springs, El Dorado, Somerset, Pollock Pines, Camino, Meyers, South Lake
Tahoe, Roseville, Granite Bay, Rocklin, Loomis, Penryn, Newcastle, Auburn, North Auburn, Meadow Vista, Colfax, Foresthill,
Lincoln, Sheridan, Sun City Lincoln Hills, Kings Beach, Tahoe City, Davis, El Macero, West Sacramento, Bryte, Broderick,
Southport, Woodland, Winters, Esparto, Madison, Knights Landing, Dunnigan).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Sacramento International Airport",
   "Brown Creek Correctional Institution").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.

Sacramento notes: "Florin", "Vineyard" and "Rancho Cordova" are split several ways: qualify each part with a road,
park or landmark (e.g. "Florin (Stockton Boulevard)") rather than a compass point, or use a recognised subdivision or
neighbourhood name. "Auburn Lake Trails" is a single subdivision near Cool: the large rural areas named after it need
the towns they hold (Cool, Georgetown, Garden Valley...).
