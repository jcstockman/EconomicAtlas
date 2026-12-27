# St. Louis community-area naming pass (2026-12-27)

The Metro Economic Atlas divides the St. Louis metro (St. Louis, MO-IL: St. Louis City; St. Louis, St. Charles,
Jefferson, Franklin, Lincoln and Warren counties in Missouri; Madison, St. Clair, Monroe, Clinton, Bond, Jersey,
Macoupin and Calhoun counties in Illinois) into community areas of roughly 8,000-35,000 residents. Many carry mechanical
names: compass suffixes in brackets ("Southwest O'Fallon (Southwest)", "Victoria (Central)", "Marine (North)",
"Jeff Vanderlou & Greater Ville (East)"), compass prefixes ("Far Northeast St. Louis County", "Northwest Florissant"),
doubled lists ("Shrewsbury & Maplewood & Rock Hill", "Northeast Mehlville & Southwest Mehlville") or a small village
standing for a large rural area ("Byrnesville", "Jarvis", "Aspenhoff", "Moro", "Gilead"). St. Louis City's areas follow
its official neighbourhoods (e.g. Downtown, Downtown West, Midtown, Central West End, The Grove, Forest Park Southeast,
Botanical Heights, Shaw, Tower Grove East, Tower Grove South, Benton Park, Soulard, Lafayette Square, Dutchtown, Bevo Mill,
Carondelet, Holly Hills, Princeton Heights, St. Louis Hills, Lindenwood Park, The Hill, Southwest Garden, Clifton Heights,
Hi-Pointe, Skinker DeBaliviere, Visitation Park, The Ville, Greater Ville, JeffVanderLou, Fairground, Hyde Park, College
Hill, O'Fallon, Penrose, Walnut Park, Baden, North Pointe, Mark Twain, Kingsway, Wells-Goodfellow, Hamilton Heights). In the
counties use municipalities, CDPs and recognised areas (e.g. Spanish Lake, Black Jack, Old Jamestown, Castle Point,
Glasgow Village, Bellefontaine Neighbors, Riverview, Moline Acres, Pasadena Hills, Normandy, Pine Lawn, Wellston,
Pagedale, Vinita Park, Breckenridge Hills, Woodson Terrace, Edmundson, Champ, Creve Coeur, Town and Country, Frontenac,
Des Peres, Sunset Hills, Green Park, Mehlville, Oakville, Lemay, Affton, Concord, Sappington, Fenton, Valley Park,
Ellisville, Clarkson Valley, Wildwood, Defiance, Augusta, Cottleville, Dardenne Prairie, St. Paul, Foristell, Moscow Mills,
Hawk Point, Silex, High Ridge, House Springs, Cedar Hill, Hillsboro, De Soto, Herculaneum, Pevely, Crystal City,
Barnhart, Arnold, Antonia; in Illinois Granite City, Pontoon Beach, Glen Carbon, Maryville,
Troy, St. Jacob, Marine, Highland, Worden, Staunton, Bunker Hill, Brighton, Grafton, Hardin, Jerseyville, Carlinville,
Gillespie, Greenville, Carlyle, Breese, Trenton, Aviston, Germantown, New Baden, Lebanon, Mascoutah, Shiloh, Scott Air
Force Base, Swansea, Fairview Heights, Washington Park, Brooklyn, Sauget, Dupo, Columbia, Waterloo, Valmeyer).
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
   area spans both. Never more than two names. A hyphenated official name ("Wells-Goodfellow") counts as one name.
3. When a city or neighbourhood is split into several areas and no distinct recognised names exist for the parts,
   qualify it with a landmark, park, avenue, college or station in parentheses instead of a compass point. Use a
   compass word only as a last resort, and then a single one.
4. No two areas in the whole metro may share a name (check `all_names.txt` for names outside your brief); within your
   brief make every proposed name unique.
5. At most 40 characters. Use the usual local spelling and capitalisation.
6. Never name an area by ethnicity, race, religion or politics (an established neighbourhood name such as "Little
   Saigon" is acceptable only as the established name it is; do not introduce new ones).
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("August A. Busch Memorial Conservation Area",
   "Scott Air Force Base").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.

St. Louis notes: an area that holds two municipalities of the same county may join them with " & " (two names only);
an area of St. Louis City keeps the city's own neighbourhood names. Several Illinois and Jefferson County areas are rural
townships: name them for their largest towns, not a crossroads.
