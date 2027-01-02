# Grand Rapids review (2027-01-01)

The remaining reviews skip sub-metros (owner, 2027-01-01): districts, sub-districts and names only.

- `diag.py 24340`: first-pass diagnostics against release 3.54, with community detail and tested groupings
  (`diag_output.txt`; `probe.py` holds the groupings).
- `build.py OUT`: today and the draft (all four proposals: six districts in place of three, Grand Rapids 199k, South Kent
  244k, North & East Kent 233k, Barry, Ionia & Montcalm 200k, Lakeshore 159k and East Ottawa 149k, the last two under the
  160k guide; the Grand Rapids city sub-district, 199k, in two, Grand Rapids: North End & West Side 102k and Grand Rapids:
  South & East Side 96k; Ottawa regrouped, Walker to Walker, Comstock Park & Sparta 80k, Allendale & Northeast Ottawa 58k,
  Grand Haven & Spring Lake 63k, Georgetown, Jenison & Hudsonville 91k). All units in one piece (the "pt 2" parts in
  today's diagnostics are zero-area slivers). Metrics and review JSON (`page/grr_review.json`). 16 sub-districts in place
  of 14.
- `naming_briefs.py`, `naming/`: the naming pass (one agent, two briefs: Kent County; the other counties). 32 areas
  briefed, 26 renamed, 17 flagged for a local check. Notes from the agent: several rural names pointed at the wrong places
  ("Bloomer & Montcalm Townships & McBride" holds Stanton and Sheridan; "McBride (West)" holds Lakeview and Six Lakes;
  "Orangeville & Barry Townships" holds no Orangeville, now Delton & Prairieville); Portland city is split about in half
  between two Ionia areas (Portland & Lyons; Lake Odessa & Danby Township); Woodland Mall lies in Millbrook & Ridgemoor,
  not Kentwood; Wyoming's parts take local area and school-district names (Godfrey-Lee & Wyoming Park, Rogers Heights &
  Godwin Heights, Burlingame Heights, Wyoming (Gezon Park)); Holland Township's halves take landmarks (West Ottawa, Chicago
  Drive). Web fetch was blocked for the agent; checks rest on search summaries and Census boundaries.
- `page/`: the review page (artifact "Grand Rapids boundaries review", https://claude.ai/artifact/WAPhE8pwoZuC9qnWcs9wTk,
  db-backed review sheet, collection `notes`).
