# Fixing the open review flags of geography release 3.1

The Metro Economic Atlas divides each of 111 US metro areas into a ladder of areas:
sub-metros > districts > sub-districts > community areas (neighbourhood-sized, ~10-35k residents).
Release 3.1 was drawn bottom-up for local coherence; local reviewers then flagged groupings that make no local sense.
Your job: settle every flag in your metros with concrete, checked edits.

## Files and tools (run from `regions/pilot/`)

- Flags: `out32/flags32.csv` (columns flag, cbsa, level, id, note). Your metros are in `out32/edits/metrosN.txt`.
  IDs in the reviewer's prose ("SDN01", "DN02", "[first run ...]") are from an earlier draft and do NOT match the
  current IDs: go by the place names. The `id` column and the "move to <id>" target are current IDs.
- Look at a metro: `python3 fix32.py --cache $C show CBSA` lists every district (D), sub-district (SD) and community
  area (C) with name, residents (pop), activity (act = residents + a third of jobs; sizes are checked on act),
  centre (lon, lat), county, main places and the areas it touches (with each touching C's sub-district).
- Your edits: `out32/edits/groupN.csv` with header `flag,op,a,b,name,note`.
- Check: `python3 fix32.py --cache $C check out32/edits/groupN.csv` applies them to a copy and lists problems in the
  metros you touched. `NEW` lines are problems you created; lines without NEW existed in 3.1 already. `EDIT` lines are
  edits that failed. Do not write anything else, and do not run `apply`.
- `C=/tmp/claude-0/-home-user-EconomicAtlas/c0111f4e-2fb8-526e-8c11-1d498c943f69/scratchpad/xw_cache`
- For scratch files use only `out32/work/gN/` (your own folder).

## Ops (see the docstring of fix32.py)

| op | a | b | name |
|---|---|---|---|
| move_c | community | sub-district | |
| move_sd | sub-district | district | |
| new_sd | communities `;`-separated | optional district | new sub-district's name |
| new_d | sub-districts `;`-separated | | new district's name |
| merge_sd | sub-district (ends) | sub-district | |
| merge_d | district (ends) | district | |
| move_t | tracts `;`-separated | community | |
| new_c | tracts `;`-separated | optional sub-district | new community's name |
| rename | community / subdistrict / district | id | new name |
| resolve | | | (note says why: fixed by another edit, or declined and why) |

New areas are called NEWSD1, NEWD1, NEWC1 ... in file order (numbered across your whole file); later rows may use
these names. Put the flag number (F001...) on each row; several rows may share a flag.

## Rules

1. Every flag in your metros gets at least one row. Fix it if a sensible fix exists; otherwise `resolve` with a short
   reason (e.g. "Rosamond is cut off from Mojave by DN boundaries; moving it leaves Arvin SD under 35k").
2. Finish with **no NEW problems** except `note:` lines (island parts). Every area in one piece, sub-districts in one
   district, districts in one sub-metro, sizes within the bands shown at the top of `show`, names unique in the metro.
   If the only fix needs a size slightly outside the band, prefer a different fix; if none exists, resolve and say so.
3. Prefer the smallest change: moves over new areas; keep areas' IDs where you can. Do not move areas between
   sub-metros unless the flag asks for exactly that and the result is clearly better (sub-metros were curated).
4. Splits ("ring", "crescent", "split west from east"): new_sd / new_d with the pieces of one side; make sure both
   sides are in one piece and within size bands.
5. Names: plain local place names, "A, B & C" style, at most 44 characters, unique in the metro. A new area must have
   a name. When an edit takes the named place out of an existing area (e.g. an SD named "Hoover & Fairfield" loses
   Fairfield), rename that area too. Districts and sub-districts named after a big city's part use "City: Part".
   Fix obscure or placeholder names that a flag names.
6. Use your own knowledge of US geography (roads, rivers, mountains, which towns look to which). Do not browse the web.
7. Report at the end: flags fixed, flags resolved without change (with reasons), and any doubts, briefly.
