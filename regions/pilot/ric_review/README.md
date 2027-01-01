# Richmond review (2027-01-01)

The remaining reviews skip sub-metros (owner, 2027-01-01): districts, sub-districts and names only.

- `diag.py 40060`: first-pass diagnostics against release 3.50, with community detail and tested groupings (`diag_output.txt`).
- `build.py OUT`: today and the draft (all four proposals: Chesterfield & Tri-Cities, 563k, in three districts, Tri-Cities
  210k, North Chesterfield 198k and Southwest Chesterfield 155k; Richmond, Eastern Henrico & Mechanicsville, 420k, and
  Western Henrico, Hanover & Goochland, 406k, regrouped into four, City of Richmond 237k, Eastern & Northern Henrico 134k,
  Western Henrico 209k and Hanover, New Kent, Goochland & Powhatan 246k (keeping Mechanicsville with eastern Henrico gave a
  vote spread of 39.7); Brandermill, Swift Creek & Ettrick, 155k, in two). Metrics and review JSON (`page/ric_review.json`).
  Seven districts in place of three; 18 sub-districts in place of 17.
- `naming_briefs.py`, `naming/`: the naming pass (one agent, two briefs: Richmond and Henrico; outer counties). 41 areas
  briefed, 40 renamed, 14 flagged for a local check; Fort Lee and Fort Pickett, missed by the briefs, added by hand as Fort
  Gregg-Adams and Fort Barfoot (renamed 2023). Notes from the agent: "Far West" is a planning district (now Near West End);
  Henrico hybrids named from precincts and roads (Skipwith, Glen Allen (Hungary Road), Westwood & Willow Lawn); whole-county
  areas take the county or county seat (King William & West Point, Charles City, Amelia Court House, King and Queen); the
  Mechanicsville parts split south and north, not southwest and northeast (Cold Harbor, Rural Point); three Chesterfield names
  are low confidence.
- `page/`: the review page (artifact "Richmond boundaries review", https://claude.ai/artifact/SXa67mfQ4FLEVm3TWWZWe7,
  db-backed review sheet, collection `notes`).
