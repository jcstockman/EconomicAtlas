# New York boundaries review (2026-12-20)

Review page for the New York metro (CBSA 35620) at geography release 3.4: today's sub-metros, districts, sub-districts
and community areas beside two drafts, with comparison metrics, proposed community-area names and a shared review
sheet (artifact database collection `notes`; the verdict is the document `notes/verdict`).
Published at https://claude.ai/artifact/EQ6NnxB1FnaqeaudvoyK3E.

- `build.py OUTDIR` (from `regions/`): writes `ny_review.json` for `index.html`.
  - Drafts: **mix** (Brooklyn sub-districts stay on community-board lines; Flatbush/Midwood, Canarsie/Marine Park,
    Williamsburg/South Williamsburg and Borough Park/Kensington split; 6 Brooklyn districts) and **redraw** (Brooklyn
    rebuilt into 20 sub-districts and 7 districts by neighbourhood character).
  - Both: Queens 3 -> 6 districts, the Bronx 2 -> 3, Nassau 2 -> 4, Middlesex 1 -> 2; the Hamptons apart from the
    North Fork; Haverstraw and Stony Point to the Clarkstown sub-district; Forest Hills & Rego Park apart from Elmhurst
    & Corona; Queens Village to Southeast Queens; Irvington to Newark's district; Hillsborough named once.
  - Staten Island: its own sub-metro (decided 2026-12-20, separation rule; see docs/specs/geography-pilot.md).
- `naming/`: briefs, instructions and the four agents' proposals (`names_<group>.csv`, plus `names_extra.csv`):
  638 proposals, 595 changed, 355 flagged for a local check; no duplicates in the metro.

Brooklyn comparison (population-weighted spread inside units, 2024 margin in points):
sub-districts today 26.4, mix 17.2, redraw 15.4; districts 32.4, 27.2, 26.7.
