# Providence review (2026-12-31)

- `diag.py 39300`: first-pass diagnostics against release 3.42 (`diag_output.txt`).
- `build.py OUT`: today and the draft (all four proposals: two sub-metros split by the state line under the mid-size
  rule, Rhode Island and Southeastern Massachusetts; the cross-border districts redrawn, Attleboro, Taunton & Seekonk and
  Fall River, New Bedford & Dartmouth in Massachusetts, East Bay, Newport & East Providence and Providence & Cranston in
  Rhode Island; northern Rhode Island split into Pawtucket, Lincoln, Cumberland & Woonsocket and Johnston, North
  Providence & the Northwest, 144k, under the fix check's 160k district minimum), metrics, review JSON
  (`page/pvd_review.json`). Seven districts in place of five; sub-districts unchanged.
- `naming_briefs.py`, `naming/`: the naming pass (one agent, two briefs: Rhode Island; Massachusetts). 54 areas briefed,
  48 renamed, 30 flagged for a local check. Notes from the agent: Providence's East Side areas take official
  neighbourhoods (Mount Hope & Summit; Wayland & Blackstone, which leaves out Fox Point); city compass names replaced by
  villages and neighbourhoods (Knightsville, Edgewood, Pawtuxet & Lakewood, Oakland Beach & Conimicut, Darlington,
  Riverside, Flint, Highlands, Maplewood, Far North End); repeated neighbourhood names kept unique with qualifiers (West End
  (Buttonwood Park), South End (Kennedy Park), North End (Lund's Corner)); "Center" CDP doublings dropped; lowest
  confidence for Woonsocket, the Pawtucket east bank, Attleboro and Southeast Taunton; several reference sites were
  blocked, so names rest on search and the brief's coordinates.
- `page/`: the review page (artifact "Providence boundaries review", https://claude.ai/artifact/L6p9yqJuNfYt3LuEMrezU6,
  db-backed review sheet, collection `notes`).
