# Geography 3.4 edit pass: shared brief (read fully)

You are fixing local-geography problems found by a reviewer in the Metro Economic Atlas geography (release 3.3.1).
The hierarchy inside each metro (CBSA) is: community areas (C, 10-35k residents; official neighbourhoods up to 45k)
-> sub-districts (SD) -> districts (D) -> sub-metros. You write an EDITS CSV; you do not change any other file.

Tools (run from /home/user/EconomicAtlas/regions/pilot; CACHE=/tmp/claude-0/-home-user-EconomicAtlas/c0111f4e-2fb8-526e-8c11-1d498c943f69/scratchpad/xw_cache):
  python3 fix34.py --cache $CACHE show CBSA [CBSA...]   every D, SD and C of a metro with activity, residents, centroid
                                                         (lon,lat), county, main places, and what each touches
  python3 fix34.py --cache $CACHE check out35/edits/<yours>.csv
                                                         applies your edits to a copy and lists every problem; lines
                                                         marked NEW are problems your edits created; others were
                                                         already there ("as in 3.3.1"). Never write files.
Each run takes a minute or two (it loads tract adjacency). Do not run "apply". Do not edit fix34.py or any other file.
Read the top of fix34.py for the full op list. Edits CSV columns: flag,op,a,b,name,note
  move_c   a=community   b=sub-district         the community area joins b
  move_sd  a=sub-district b=district            the sub-district joins district b
  new_sd   a=communities (;-separated)  name    they form a new sub-district (b may name its district)
  new_d    a=sub-districts (;-separated) name   they form a new district in their sub-metro
  merge_sd a=sub-district b=sub-district        a's community areas join b; a ends
  merge_d  a=district b=district                a's sub-districts join b; a ends
  move_t   a=tracts (;-separated) b=community   tracts join community area b
  new_c    a=tracts (;-separated) name          tracts form a new community area (b may name its sub-district)
  rename   a=community|subdistrict|district b=id name
  move_d   a=district b=sub-metro (or a district in it)
  resolve  no change; note says why (declined, already fine)
New areas get IDs NEWSD1, NEWD1, NEWC1 ... in file order; later rows may refer to them.
Use the review finding code (e.g. H4, M3) in the flag column and a short note on every row.

Rules (in priority order):
1. Contiguity: every community area, sub-district and district is one piece on land (water gaps under 2 km are allowed;
   island groups are notes). Every community area lies in one county.
2. Sizes, by "activity" (residents + a third of jobs, as `show` prints): sub-districts 50-300k in metros of 2.5M+,
   35-210k otherwise; districts in the band `show` prints in its header line. Single-sub-district districts are
   allowed but avoid creating new ones. A district below its band may stay only if there is no sensible alternative.
3. Towns and cities that fit stay whole: a town under 35k in one community area where possible, a town that fits a
   sub-district in one sub-district, a principal city that fits a district in one district. Do not put a separate
   incorporated town inside units named for a big city.
4. Cores first: the core city's units are compact and sector-shaped; no horseshoe or ring that wraps another unit.
5. Compact shapes; follow county lines, rivers and freeways where possible.
6. Names: every new or changed unit needs a good local name (places it holds, largest first; "&" lists of at most 3;
   at most 44 characters; unique within the metro and level). Rename a unit whose name no longer fits after a move.
   No compass-only suffixes at sub-district/district level.
Do NOT move tracts between counties' pieces in a way that splits a community area across counties.
Keep the number of edits proportionate: fix what the finding says, minimally, without redrawing unrelated areas.

When done: make sure `check` reports 0 edit errors and no NEW problem you could avoid (explain any left in the note
column, e.g. a size exception you accept). Reply with: the file path, the number of rows, each finding you handled
and how (one line each), anything you declined and why, and any NEW problem left. Do not commit.
The findings text is in /home/user/EconomicAtlas/docs/reviews/2026-12-19/geography.md (read your findings there).
Scratch lists from the reviewer: /tmp/claude-0/-home-user-EconomicAtlas/c0111f4e-2fb8-526e-8c11-1d498c943f69/scratchpad/review5/geo/towns.txt and small_towns_split.csv.
