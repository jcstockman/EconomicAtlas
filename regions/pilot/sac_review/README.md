# Sacramento review (2026-12-28)

- `diag.py 40900`: first-pass diagnostics against release 3.29 (now handles metros without sub-metros).
- `build.py OUT`: today and the draft (all six proposals), metrics, review JSON (`page/sac_review.json`); the metro has no
  sub-metros, so the whole metro stands as one top-level area.
- `naming_briefs.py`, `naming/`: the naming pass (two agents: Sacramento County; Placer, El Dorado and Yolo counties). 125
  areas briefed, 123 renamed, 100 flagged for a local check. Notes from the agents: Roseville, Rocklin and Lincoln follow
  their specific-plan and planned communities; Florin, Vineyard and Rancho Cordova parts are qualified by roads; the
  "Auburn Lake Trails" areas are Cool & Pilot Hill and Georgetown & Garden Valley; Natomas, the South Area, Citrus Heights,
  Antelope, North Highlands and Carmichael rest on road qualifiers that a local should replace with neighbourhood names.
- `page/`: the review page (artifact "Sacramento boundaries review", https://claude.ai/artifact/433reJebF7e78sG3HzCX6d, db-backed review sheet, collection `notes`).
