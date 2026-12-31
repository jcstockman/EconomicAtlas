# Oklahoma City review (2026-12-31)

- `diag.py 36420`: first-pass diagnostics against release 3.44 (`diag_output.txt`).
- `build.py OUT`: today and the draft (all four proposals: two sub-metros by county under the mid-size rule, Oklahoma
  County, Logan & Lincoln and Cleveland, Canadian, Grady & McClain; the Oklahoma City district in two, West & Northwest and
  Central, North & Southeast; sub-district fixes: Spencer & Nicoma Park to Midwest City & Del City, Norman & Noble split
  into Norman and East Norman & Noble, far southeast Oklahoma City to South & Far Southeast), metrics, review JSON
  (`page/okc_review.json`). Five districts in place of four; 18 sub-districts in place of 17.
- `naming_briefs.py`, `naming/`: the naming pass (one agent, two briefs: Oklahoma County; outer counties). 59 areas
  briefed, all 59 renamed, 42 flagged for a local check. Notes from the agent: both "Newalla" areas were mislabelled (the
  west one is Oklahoma City (Sooner Road)); the Logan County "Lakeview" and Lincoln County "Payson" areas take their towns
  (Crescent & Cashion, Waterloo, Langston & Coyle; Meeker, Wellston & Carney, Prague); "Wheatland" is already taken, so
  Western Heights (low confidence); Purcell's place shares look wrong (Purcell & Goldsby, Wayne & Dibble, flagged);
  northwest and far-west Oklahoma City parts use road names (Council Road, Hefner Road, Cimarron Road) and several
  landmark names are low confidence; reference sites were blocked, so names rest on search and the brief's coordinates.
- `page/`: the review page (artifact "Oklahoma City boundaries review", https://claude.ai/artifact/SFArQjAkUfx95iA6VsqbDn,
  db-backed review sheet, collection `notes`).
