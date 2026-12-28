# Portland community-area naming pass (2026-12-28)

The Metro Economic Atlas divides the Portland metro (Portland-Vancouver-Hillsboro, OR-WA: Multnomah, Washington,
Clackamas, Columbia and Yamhill counties in Oregon; Clark and Skamania counties in Washington) into community areas of
roughly 8,000-35,000 residents. Many carry mechanical names: compass suffixes in brackets ("Buckman Community Association
(South)", "Mt. Tabor & North Tabor (Northeast)", "Downtown Vancouver (West)", "Hockinson (East)", "Fern Prairie (West)"),
colon qualifiers ("East Vancouver: Officers Row", "Portland: ...") or compass prefixes ("Northeast Oregon City", "South
Lake Oswego", "Far East Vancouver"). Portland's 94 neighbourhood associations are the city's recognised names (e.g. Old
Town, Pearl District, Goose Hollow, Northwest District, Hillside, Sylvan-Highlands, Southwest Hills, Hillsdale,
Multnomah, Maplewood, Markham, West Portland Park, Collins View, South Portland, Kerns, Buckman, Hosford-Abernethy,
Brooklyn, Sellwood-Moreland, Eastmoreland, Reed, Creston-Kenilworth, Richmond, Sunnyside, Montavilla, Mt. Tabor, North
Tabor, Laurelhurst, Hollywood, Grant Park, Beaumont-Wilshire, Alameda, Irvington, Eliot, Boise, King, Woodlawn,
Concordia, Vernon, Sabin, Kenton, Arbor Lodge, Overlook, St. Johns, Cathedral Park, University Park, Portsmouth,
Piedmont, Humboldt, Cully, Roseway, Madison South, Parkrose, Argay Terrace, Hazelwood, Mill Park, Centennial, Powellhurst-
Gilbert, Lents, Pleasant Valley, Brentwood-Darlington, Woodstock, Foster-Powell, Mt. Scott-Arleta). Elsewhere use cities,
CDPs and recognised areas (e.g. Rockwood, Wilkes, Hazelwood, Fairview, Wood Village, Troutdale, Corbett, Raleigh Hills,
Garden Home, West Haven, Cedar Hills, Cedar Mill, Bethany, Rock Creek, Tanasbourne, Orenco, Reedville, Cooper Mountain,
Bull Mountain, Metzger, Durham, Oak Grove, Jennings Lodge, Johnson City, Clackamas, Damascus, Boring, Barlow, Mulino,
Beavercreek, Redland, Hazel Dell, Felida, Salmon Creek, Orchards, Five Corners, Minnehaha, Walnut Grove, Cascade Park,
Fisher's Landing, Mill Plain, Fruit Valley, Uptown Village, Arnada, Esther Short, Brush Prairie, Meadow Glade, Yacolt,
Amboy, La Center, Fern Prairie, Prune Hill, Stevenson, Carson, North Bonneville, Scappoose, St. Helens, Rainier,
Vernonia, Clatskanie, Dundee, Lafayette, Carlton, Dayton, Amity, Sheridan, Willamina).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Portland International Airport",
   "Brown Creek Correctional Institution").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.

Portland notes: an area that follows one neighbourhood association takes its plain name ("Buckman", not "Buckman
Community Association"); an association split between areas is qualified by a street, park or landmark (e.g. "Buckman
(Burnside)", "Mt. Tabor (Hawthorne)") rather than a compass point. In Vancouver use its neighbourhood associations
(Esther Short, Hough, Arnada, Shumway, Carter Park, Hudson's Bay, Fourth Plain Village, Rose Village, Bagley Downs, Burton
Evergreen, Ellsworth Springs, Cascade Highlands, Fircrest, Landover-Sharmel, Image, Marrion, Northwest, Fruit Valley,
Bennington, Vancouver Heights, Mill Plain, Fisher's Landing).
