# Los Angeles boundaries review (2026-12-12)

Review page for the Los Angeles metro (CBSA 31080) at geography release 3.2: sub-metros, districts, sub-districts and
community areas, with automatic flags and a shared review sheet (artifact database collection `notes`).
Published at https://claude.ai/artifact/PSMUZgtMBDaNTnrLNMTv1E.

- `index.html`: the page (fetches `la_review.json` beside it).
- `proposal.py`: adds the draft regrouping (layers `pd`, `ps`) to `la_review.json`:
  `python3 regions/pilot/la_review/proposal.py <dir with la_review.json>`, run from `regions/`.

First notes (owner, 2026-12-12): districts Westside, Hollywood & Mid-City; Glendale, Hollywood & Northeast LA; and
El Monte, Montebello & Arcadia need a better shape; Northeast San Fernando Valley moves to another sub-metro; sub-metros
Santa Clarita & Antelope Valley, Westside & South Bay and Central LA & Eastside need change. The draft regroups whole
sub-districts only (no sub-district or community area changes), so applying it is a districts/sub-metros edit in a
geography release.
