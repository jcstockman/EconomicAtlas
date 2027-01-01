# Fresno review (2027-01-01)

The remaining reviews skip sub-metros (owner, 2027-01-01): districts, sub-districts and names only.

- `diag.py 23420`: first-pass diagnostics against release 3.52, with community detail and tested groupings (`diag_output.txt`).
- `build.py OUT`: today and the draft (all four proposals: Southeast Fresno, Clovis & Sanger, 467k, in two districts,
  Clovis, Sanger & Reedley 237k and Southeast Fresno 230k; Central & North Fresno, 369k, in two, North Fresno 204k and
  Downtown & West Fresno 175k, which takes the southwest Fresno area, 10k, from the Kerman district, now 190k; the oversized
  sub-districts split, Roosevelt & McLane into Fresno: McLane & Sunnyside 82k and Fresno: Roosevelt & Downtown East 88k,
  Downtown, Fresno High & West into West Fresno: Pratton & Bullard 70k and Fresno: Fresno High, Roeding & Downtown 105k).
  Metrics and review JSON (`page/fat_review.json`). Six districts in place of four; 13 sub-districts in place of 11.
- `naming_briefs.py`, `naming/`: the naming pass (one agent, two briefs: Fresno, Clovis, Sanger and Reedley; the rest).
  51 areas briefed, all renamed, 43 flagged for a local check; plus one by hand: the existing "Fowler" area holds Malaga,
  Easton and Washington Colony, not Fowler city, so it becomes Malaga & Easton and Fowler city's area ("Southeast Fresno &
  Fowler") becomes Fowler. Notes from the agent: "Pratton", "Melvin" and "Storey" are not local names (West Area, Old Town
  Clovis, Parksdale & Madera Ranchos); labels on the wrong places fixed (Old Town Clovis, Fresno State & El Dorado Park,
  Pinedale & River Park, Highway City, Figarden); many central and southeast Fresno parts keep the planning-area label with
  a school, park or street in brackets; fresno.gov and Wikipedia were blocked, so placements rest on geometry and search.
- `page/`: the review page (artifact "Fresno boundaries review", https://claude.ai/artifact/XPTqNGMczMRx9ak3f3j9Yv,
  db-backed review sheet, collection `notes`).
