# Louisville review (2027-01-01)

The remaining reviews skip sub-metros (owner, 2027-01-01): districts, sub-districts and names only.

- `diag.py 31140`: first-pass diagnostics against release 3.49, with community detail and tested groupings (`diag_output.txt`).
- `build.py OUT`: today and the draft (all four proposals: South End, Okolona & Jeffersontown, 373k, in two districts, South
  End & Shively 176k and Jeffersontown, Okolona & Fern Creek 197k; their oversized sub-districts split, Louisville: Shively &
  Iroquois Park 59k / Pleasure Ridge Park & Valley Station 117k, and Jeffersontown & Buechel 106k / Okolona & Fern Creek 91k;
  an even north-south South End split leaves two Iroquois Park areas cut off; Southern Indiana, which holds Meade County,
  Kentucky, in two, New Albany & Jeffersonville 164k and Corydon, Salem, Charlestown & Meade County 148k, a little under the
  160k guide). Metrics and review JSON (`page/lou_review.json`). Eight districts in place of six; 18 sub-districts in place of 16.
- `naming_briefs.py`, `naming/`: the naming pass (one agent, two briefs: Jefferson County; outer counties). 61 areas
  briefed, 59 renamed (the two Fort Knox areas kept), 30 flagged for a local check. Notes from the agent: planning-district
  labels mapped through 2000 census places and the old-city neighbourhood map (South-Central Dixie -> Pleasure Ridge Park and
  Valley Station; Northwest Core -> Shawnee & Portland; Southeast Core (Northeast) -> Highlands; Northeast Core & East Core ->
  Crescent Hill & Clifton); Okolona, Newburg, Highview and Fern Creek each span two or three areas; the "Iroquois Park" areas
  mostly surround the park (Beechmont & Iroquois Park, Iroquois & Kenwood Hill, Auburndale, Parkwood); crossroads
  placeholders replaced (Buck Grove, Mott Station, Galena, Nazareth, Hooper); split cities qualified in parentheses; some
  local sources were blocked, so Parkwood and Auburndale are only partly verified.
- `page/`: the review page (artifact "Louisville boundaries review", https://claude.ai/artifact/FiWN6fhArrTtEsbUtLoycA,
  db-backed review sheet, collection `notes`).
