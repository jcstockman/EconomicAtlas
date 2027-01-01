# Salt Lake City review (2027-01-01)

The remaining reviews skip sub-metros (owner, 2027-01-01): districts, sub-districts and names only.

- `diag.py 41620`: first-pass diagnostics against release 3.51, with community detail and tested groupings (`diag_output.txt`).
- `build.py OUT`: today and the draft (all four proposals: West Valley, West Jordan & Tooele, 480k, in two districts, West
  Valley, Kearns & Taylorsville 234k and West Jordan, Magna & Tooele 246k; Salt Lake City, Millcreek & Murray, 395k, in two,
  Salt Lake City 212k and Millcreek, Murray & Holladay 183k; sub-districts rebalanced, 16 in place of 13 and 54k-112k in
  place of 37k-178k: West Valley City 94k / Kearns & West Valley City (West) 84k, West Jordan 91k (with the South Valley
  airport, which touches it) / Magna & Oquirrh 67k, Herriman 77k / Riverton & Bluffdale 54k, and Midvale & North Sandy 65k,
  Sandy & Draper 72k, Cottonwood Heights & East Sandy 79k). Metrics and review JSON (`page/slc_review.json`).
- `naming_briefs.py`, `naming/`: the naming pass (one agent, two briefs: Salt Lake City, Millcreek, Murray, Sandy, Draper and
  Midvale; the west side and Tooele County). 59 areas briefed, 55 renamed, 43 flagged for a local check (most on the split
  west-side suburbs, placed from search summaries and coordinates). Notes from the agent: "East Millcreek, East Bench &
  Yalecrest" is East Millcreek & Olympus Cove (the shape also takes in the Salt Lake City foothills; may be worth re-cutting);
  wrong names fixed (East Central & University, East Liberty Park, Midvale, Grantsville); the downtown split runs east-west
  (Capitol Hill & Gateway; Downtown & Ballpark); West Valley City takes its old community names (Granger, Hunter, Redwood &
  Chesterfield); Herriman's areas follow the city's own community areas.
- `page/`: the review page (artifact "Salt Lake City boundaries review", https://claude.ai/artifact/QESQmhpJCsqxavxE9TiD7s,
  db-backed review sheet, collection `notes`).
