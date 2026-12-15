# Los Angeles boundaries review (2026-12-12)

Review page for the Los Angeles metro (CBSA 31080) at geography release 3.2: sub-metros, districts, sub-districts and
community areas, with automatic flags and a shared review sheet (artifact database collection `notes`).
Published at https://claude.ai/artifact/PSMUZgtMBDaNTnrLNMTv1E.

- `index.html`: the page (fetches `la_review.json` beside it).
- `proposal.py`: adds the draft regrouping (layers `pd`, `ps`) to `la_review.json`:
  `python3 pilot/la_review/proposal.py <dir with la_review.json> <cache dir with cb_2020_us_tract_500k.zip>`, run from `regions/`.

First notes (owner, 2026-12-12): districts Westside, Hollywood & Mid-City; Glendale, Hollywood & Northeast LA; and
El Monte, Montebello & Arcadia need a better shape; Northeast San Fernando Valley moves to another sub-metro; sub-metros
Santa Clarita & Antelope Valley, Westside & South Bay and Central LA & Eastside need change. The draft regroups whole
sub-districts only (no sub-district or community area changes), so applying it is a districts/sub-metros edit in a
geography release.

Round 2 notes (owner): "Malibu, Palisades, Brentwood to Westside?" and "If absorbing Malibu area, possibly lose Venice?".
The draft now splits two sub-districts along community-area lines: Malibu, Pacific Palisades & Brentwood (80k) joins the
Westside, Calabasas, Agoura Hills & Westlake Village (57k) stays with the West Valley; Westchester, Playa Vista & LAX
(70k) joins the South Bay while Venice, Mar Vista & Palms (178k) stays on the Westside (moving Venice alone would cut
Culver City off from the Westside). Three community areas are rebuilt from tracts, because today's
"Calabasas & Westlake Village (West)" is half Malibu: Malibu & Topanga (22k), Agoura Hills & Westlake Village (29k),
Calabasas & Hidden Hills (28k). Compactness (Polsby-Popper on sub-district shapes): Westside 0.09 with Malibu, 0.14 with
only Palisades and Brentwood, 0.19 in the first draft.

Round 3 (owner: "your call on Malibu"): Malibu and Topanga stay with Calabasas, Agoura Hills and Westlake Village (the
Las Virgenes-Malibu Council of Governments cities) as the sub-district Malibu, Calabasas & Agoura Hills (79k) in
West Valley, Malibu & Calabasas (610k, compactness 0.19); only Pacific Palisades & Brentwood (58k) join the Westside:
Westside & Beverly Hills (592k, 0.14). Westchester, Playa Vista & LAX still go to the South Bay.

## Outcome

The third draft (Pacific Palisades and Brentwood to the Westside, Malibu kept with Calabasas, Agoura Hills and Westlake Village; Westchester to the South Bay) was applied as geography release 3.3 by `regions/pilot/fix33.py` with the edits in `regions/pilot/out33/edits/la.csv`; see `docs/specs/geography-pilot.md`, "Geography release 3.3".
