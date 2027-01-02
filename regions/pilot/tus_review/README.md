# Tucson review (2027-01-02)

The remaining reviews skip sub-metros (owner, 2027-01-01): districts, sub-districts and names only.

- `diag.py 46060`: first-pass diagnostics against release 3.57, with community detail and tested groupings
  (`diag_output.txt`; `probe.py` holds the groupings).
- `build.py OUT`: today and the draft (all three proposals: six districts in place of three, Tucson: Central, North &
  South Side 278k, East Tucson 220k, Vail, Sahuarita & Green Valley 165k, Drexel Heights, Three Points & Ajo 114k,
  Marana, Casas Adobes & Flowing Wells 171k, Oro Valley & Catalina Foothills 126k; four under the 160k guide, all above
  the floor; the two largest city sub-districts in two each, Tucson: East Side & Far East, 155k, into Tucson: East Side
  95k and Tucson: Far East 60k, and Tucson: South Side & Downtown, 145k, into Tucson: Downtown & South Side 77k and
  Tucson: Midvale Park & Sunnyside 68k, named after the naming pass). All units in one piece (the "pt" parts in today's
  diagnostics are zero-area slivers). Marana with Oro Valley, and Casas Adobes with the Foothills, was tested and left a
  district in two pieces. Metrics and review JSON (`page/tus_review.json`). 14 sub-districts in place of 12.
- `naming_briefs.py`, `naming/`: the naming pass (one agent, two briefs: today's Tucson district; the rest). 48 areas
  briefed, 46 renamed, 35 flagged for a local check; plus one by hand: "Kolb Road (Voyager RV Resort)" named a business,
  so it becomes Kolb Road (Interstate 10). Notes from the agent: strong matches to published boundaries (Sunnyside &
  Elvira, Amphi & Keeling, Garden District); former CDPs for south-side pieces (Drexel-Alvernon, Littletown); "Vail" and
  "Corona de Tucson" used once each (by CDP share); the far east and southeast side names come from the Ward 4
  neighbourhood list and are the weakest; outer areas take planned communities (Continental Ranch, Gladden Farms, Dove
  Mountain, Rancho Sahuarita, Quail Creek, Rancho Vistoso). The city's own site was not reachable for the agent; checks rest
  on search summaries.
- `page/`: the review page (artifact "Tucson boundaries review", https://claude.ai/artifact/BqHBHLxo77yNBgYYhLsQjh,
  db-backed review sheet, collection `notes`).
