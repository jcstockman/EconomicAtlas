# Birmingham review (2027-01-01)

The remaining reviews skip sub-metros (owner, 2027-01-01): districts, sub-districts and names only (Birmingham was earlier
named for sub-metros; dropped before its review).

- `diag.py 13820`: first-pass diagnostics against release 3.53, with community detail and tested groupings (`diag_output.txt`).
- `build.py OUT`: today and the draft (all four proposals: Birmingham, Hoover & Bessemer, 462k in three pieces, regrouped
  into Birmingham & Bessemer 238k and Over the Mountain & Hoover 177k, with Hueytown & Pleasant Grove to the north side;
  North Jefferson, St. Clair & Walker, 427k, in two, Trussville, Gardendale & Hueytown 250k and Walker, Blount & St. Clair
  224k; Shelby, Chilton & Bibb, 309k, in two, North Shelby 170k and Calera, Columbiana, Chilton & Bibb 139k; the Birmingham
  city sub-district, 178k, in two, Birmingham: East Lake & North Birmingham 89k and Birmingham: Ensley, West End & Southside
  89k). Splitting the 127k Trussville, Center Point & Irondale sub-district was tested; both halves came out in two pieces.
  Metrics and review JSON (`page/bhm_review.json`). Six districts in place of three; 15 sub-districts in place of 14.
- `naming_briefs.py`, `naming/`: the naming pass (one agent, two briefs: Jefferson County; the other counties). 37 areas
  briefed, all renamed, 17 flagged for a local check; plus one by hand: "Meadowbrook & Eagle Point" holds none of Eagle Point
  (which lies wholly in the neighbouring area, now Highland Lakes & Eagle Point), so it becomes Meadowbrook. Notes from the
  agent: places split in name but whole in fact take the plain city name (Center Point, Vestavia Hills, Jasper, Pelham,
  Alabaster, Helena, Chelsea, Clanton, Oneonta); areas named for places they don't contain renamed (Oneonta parts, Collins
  Chapel, "Clanton (Southwest)"); Hoover's areas take local names (Bluff Park, Ross Bridge, Riverchase, Greystone); the
  rural crossroads names are the weakest (Concord & Sylvan Springs, Corner & Bagley); Birmingham areas take the city's
  community names (Pratt City, Ensley, Smithfield, West End, Woodlawn, Roebuck).
- `page/`: the review page (artifact "Birmingham boundaries review", https://claude.ai/artifact/YXiCmVm1jTqRJkshjQH9Pc,
  db-backed review sheet, collection `notes`).
