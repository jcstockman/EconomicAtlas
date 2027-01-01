# Little Rock review (2027-01-01)

Little Rock is one of four covered metros under 1.5M given sub-metros (owner, 2027-01-01; docs/specs/subregions-districts.md).

- `diag.py 30780`: first-pass diagnostics against release 3.48, with community detail and tested groupings (`diag_output.txt`).
- `build.py OUT`: today and the draft (all four proposals: two sub-metros from today's districts, Little Rock & Pulaski
  County 405k and Saline, Faulkner & Lonoke 373k; Landmark, south of the river, from the North Little Rock district to
  Little Rock, 232k, leaving North Little Rock, Jacksonville & Maumelle at 172k; Little Rock's downtown and south
  sub-district in two, Little Rock: Downtown & Central 76k and South Little Rock & Landmark 61k; the north shore regrouped,
  Jacksonville & Sherwood 99k and North Little Rock & Maumelle 73k, in place of Jacksonville & Maumelle, on opposite sides of
  the county). "North Little Rock (East)" was first proposed to move south with Landmark; the naming pass found most of its
  residents on the north bank (McAlmont, Galloway), so it stays on the north shore. Metrics and review JSON
  (`page/lrk_review.json`). Four districts; ten sub-districts in place of nine.
- `naming_briefs.py`, `naming/`: the naming pass (one agent, two briefs: Pulaski County; outer counties). 23 areas briefed,
  23 renamed, 15 flagged for a local check. Notes from the agent: the "Downtown Little Rock (West/East)" areas are John
  Barrow & Boyle Park and Central High & Oak Forest, and the real downtown sits in "Central Little Rock" (now Downtown &
  Hillcrest); obscure map points replaced (Pebble Beach Park, Douglas Corner, Rusty Pines); the rural area called just
  "Little Rock" becomes Roland & Ferndale and Far West Little Rock becomes Chenal Valley & Pinnacle; downtown Benton lies in
  "South Benton" (now Benton (Downtown)); "Jacksonville (South)" is the whole city.
- `page/`: the review page (artifact "Little Rock boundaries review", https://claude.ai/artifact/L1RVQZMqQfAHNLypqyptnx,
  db-backed review sheet, collection `notes`).
