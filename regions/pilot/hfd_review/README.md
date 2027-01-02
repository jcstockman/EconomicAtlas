# Hartford review (2027-01-02)

The remaining reviews skip sub-metros (owner, 2027-01-01): districts, sub-districts and names only. Connecticut counts
2024 votes by town, so community areas within one town share a margin (vote spreads of 0 inside a town).

- `diag.py 25540`: first-pass diagnostics against release 3.55, with community detail and tested groupings
  (`diag_output.txt`; `probe.py` holds the groupings).
- `build.py OUT`: today and the draft (all four proposals: six districts in place of four, Hartford, West Hartford &
  Windsor 239k, New Britain, Wethersfield & Southington 239k, East Hartford, Manchester & Glastonbury 176k, Farmington
  Valley & Enfield 182k, Vernon, Tolland & Storrs 158k, Lower Connecticut River Valley 177k unchanged; the Hartford city
  sub-district, 122k, in two, Hartford: North End & Downtown 56k and Hartford: South End & Frog Hollow 65k; South Windsor
  to Manchester & South Windsor 88k, leaving Vernon, Tolland & Ellington 90k; Lower Connecticut River & Shoreline, 105k, in
  two, Clinton, Old Saybrook & Old Lyme 63k and Haddam, East Hampton & Durham 42k). All units in one piece. A layout with
  Hartford and East Hartford together was tested and left two districts in two pieces. Metrics and review JSON
  (`page/hfd_review.json`). 18 sub-districts in place of 16.
- `naming_briefs.py`, `naming/`: the naming pass (one agent, two briefs: today's Hartford and West Hartford districts; the
  rest). 36 areas briefed, 29 renamed, 18 flagged for a local check. Notes from the agent: whole-town areas take the town's
  plain name (Avon, Bloomfield, Manchester); the Granby and Simsbury names were crossed and are now Granby & East Granby,
  Simsbury & North Granby and Weatogue; West Hartford Center is split between two areas, so its parts take Bishops Corner,
  Elmwood and Corbins Corner; New Britain is the weakest (all five flagged; Belvedere rests on listings); the airport pieces
  are Bradley International Airport and Bradley Air National Guard Base. Web fetch was blocked for the agent; checks rest on
  search summaries and the stored shapes.
- `page/`: the review page (artifact "Hartford boundaries review", https://claude.ai/artifact/CjvrwXaeJhK1cD4XeyvCbS,
  db-backed review sheet, collection `notes`).
