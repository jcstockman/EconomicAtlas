# Geography pilot: activity weights, cores, whole towns, sizes by metro (2026-12-11, v3, national run, releases 3.0 to 3.2)

A pilot redraw in five metro areas (New York, Atlanta, Phoenix, Las Vegas, Oklahoma City) under the rules the owner chose after the geography review (published review page, "Geography redraw review"). Nothing here replaces released geography: the pilot lives in `regions/pilot/` and its outputs in `regions/pilot/out/`. A national redraw would follow the owner's review of these five.

## Rules decided (2026-12-11)

1. **Jobs count at 3:1** (residents plus a third of LODES 2024 workplace jobs, scaled so each metro's total equals its residents) for sub-districts, districts and sub-metros. Community areas stay on residents: even at 3:1 Midtown–Times Square would count as 210k.
2. **Cores first.** The first-named principal city of the CBSA title (when it is 4.5M or less) is drawn first, as its own district, or as round(activity ÷ target) districts when it is over the district ceiling, built from its own sub-districts only.
3. **Lines.** State, then principal city, then county, then other towns. Principal cities stay whole across county lines (Oklahoma City); a suburb that straddles a county line follows the county. Every town that fits under a level's ceiling stays whole at that level.
4. **Sub-districts replace PUMA subareas** on the ladder: whole towns of about 150k (80–250k at 3:1). PUMAs stay as a data layer (the PUMA migration flows would be shared down by residents).
5. **Sizes.** Districts by metro size (activity targets): under 1M 300k, 1–2.5M 400k, 2.5–5M 500k, 5M+ 650k; floor max(200k, 0.6 × target), ceiling min(900k, 1.4 × target). Community areas by the settlement type of their residents: urban 15k (8–25k), dense suburb and suburb 20k (10–35k), exurb 15k (8–25k), rural 10k (5–20k); a town under 35k stays one area whatever its density.

## Method (`regions/pilot/pilot_redraw.py`)

Bottom-up, so the ladder nests exactly: community area ⊂ sub-district ⊂ district ⊂ sub-metro.
- **Inputs** (`pilot_inputs.py`, cached `pilot_tracts.csv`): every tract's 2025 residents, LODES jobs, settlement type, jurisdiction (the incorporated place, or the governing town or township, holding half its 2020 residents; CDPs are soft units), and today's ladder. Adjacency: tracts joined on land (0.15 km+ of shared land boundary) or across water under 0.5 km; touching across water to 2 km (`regions/metros/tract_land.py`).
- **Frame.** Sub-metros (2.5M+ metros) start from the release 2.1 natural plan; a principal city of 4.5M or less moves whole into the sub-metro holding most of it, other towns move whole within each county.
- **Cells.** Sub-districts never cross a frame, state or county line, except that a principal city of 4.5M or less is one cell across its counties.
- **Community areas.** Inside each cell, by town (or CDP, or the county remainder): a piece that fits its density's ceiling is one area; bigger ones keep today's community areas clipped to the town, cut to the ceiling (balanced bisection) or merged to the floor. Areas under the floor join a touching area of the cell, same county first; empty water and island areas join the nearest. Today's special land-use areas are kept.
- **Sub-districts.** Community areas grouped by town (or county remainder): a town to 1.25 × 250k stays whole, county remainders to 250k, larger ones cut into about 175k parts; parts under 80k join a touching sub-district (same town, county, then smallest), a town of 60k+ stands alone rather than overfill a neighbour; a second pass lets small counties and hemmed-in towns join across a county line.
- **Districts.** Blocks: the core's districts, then towns of several sub-districts that fit, then single sub-districts. The smallest block under its target joins the touching block of least cost (size ÷ target + settlement-mix difference + 0.02 per km + 0.5 across a county line), never across a frame line, a state line between two blocks of the floor or more, or between two counties at or over the floor. Blocks left under the floor with no other way out join the core (enclaves) unless they are 200k+, which stand as their own district (size exception); any district still over the ceiling is re-cut in balanced parts.
- **Names** (`pilot_names.py`): provisional, rule-based (today's name on a 70% two-way match; else towns, county remainders by their largest community area, cores by compass). A release would name areas by local review.

## Results (pilot, before review)

| Metro | Community areas | Sub-districts (subareas) | Districts | Towns split by sub-districts, today → pilot |
|---|---|---|---|---|
| New York | 929 → 1,266 (median 15.4k) | 145 → 130 (median 158k) | 32 → 31 | 7 → 1 |
| Atlanta | 284 → 328 | 35 → 42 | 12 → 12 | 3 → 0 |
| Phoenix | 210 → 279 | 42 → 29 | 8 → 9 | 7 → 0 |
| Las Vegas | 103 → 139 | 18 → 14 | 4 → 7 | 1 → 0 |
| Oklahoma City | 63 → 80 | 8 → 10 | 4 → 4 | 0 → 0 |

- **Cores.** Atlanta's core district is now the city alone: 525k residents, 46% urban and 85% urban or dense suburb (today 818k, 31% and 69%). Las Vegas's city is two core districts (82% and 52% urban), Phoenix's three, Oklahoma City's two (with the enclaves it surrounds: The Village, Nichols Hills, Warr Acres, Bethany, Yukon, Mustang).
- **Whole towns.** No town that fits is split by a district in four of the five metros (New York keeps one tract-level edge case, Fair Lawn). Las Vegas and Oklahoma City are split only because they are larger than the district ceiling.
- **Contiguity.** Every area holds together except four slivers of 1–11k residents across water or a park.
- **Known weaknesses.** Phoenix's three core districts are uneven (810k, 444k, 438k residents) because the balanced cut works on whole sub-districts; Southwest Fulton (231k) stands as a size exception, hemmed in by the city of Atlanta within its sub-metro; some community-area names repeat parent names; names are provisional.

## v2 (2026-12-11): "keep towns whole" slightly loosened for compactness

Owner request: slightly loosen keeping towns whole in favour of compactness. Compactness is C = A² / (2π I), the settled land's area squared over its moment of inertia about its centre (1 for a disc, near 0 for long or scattered shapes); each tract is a disc of its land but at most its residents ÷ 100 per square mile, so desert, forest and farmland do not decide a shape.
- A town stays whole only when it scores 0.30+ (a community area under 35k; a sub-district town over 175k at 3:1; a district super-block); elongated towns are cut like big cities.
- Small pieces join the neighbour of least cost: 0.6 across a town line, 1.0 across a county line, 2.0 × the compactness lost (v1 always chose the same town first). A remote piece of 20k+ stands alone rather than leave its neighbour scoring under 0.2.
- The core is the built-up principal city: its exurban and rural tracts are drawn with the county around them (Oklahoma City: 75k residents of annexed farmland now with the suburbs). The core is cut into its districts first, by community areas, then sub-districts are drawn inside each part (Phoenix's three cores: 547k, 546k, 548k residents, from 810k, 444k, 438k).
- Unincorporated areas group by CDP for sub-districts (Paradise, Spring Valley, Enterprise), not one county remainder cut into slabs.
- District cost: 2.0 × compactness lost, 0.005 per km (was 0.02); districts over the ceiling are re-cut before leftovers look for a home, and a leftover may join a neighbour past the ceiling, the pair then re-cut evenly. The 200k hemmed-in exception applies only when a block has no non-core neighbour at all.

| Metro, districts | Compact today | v1 | v2 | Towns split today / v1 / v2 |
|---|---|---|---|---|
| New York | 0.68 | 0.64 | 0.70 | 0 / 1 / 0 |
| Atlanta | 0.69 | 0.71 | 0.75 | 0 / 0 / 0 |
| Phoenix | 0.66 | 0.57 | 0.57 | 3 / 0 / 0 |
| Las Vegas | 0.50 | 0.56 | 0.61 | 2 / 1 / 1 (the city, over the ceiling) |
| Oklahoma City | 0.60 | 0.49 | 0.58 | 1 / 1 / 1 (the city, over the ceiling) |

Sub-districts split no town that fits in any of the five (18 split by PUMA subareas today). Districts: New York 34, Atlanta 12, Phoenix 9, Las Vegas 8, Oklahoma City 4. Phoenix and Oklahoma City stay a little below today's compactness: Pinal County's scattered towns and the long West Valley cities, and Oklahoma City's built-up area, are hard to draw compactly while kept whole. The loosening's one cost in towns: Warr Acres (three tracts) is split between Oklahoma City's north core district and the Canadian County district; Yukon, Bethany and Mustang now join that suburban district instead of the core.

## v3 (2026-12-11): enclaves join the core; sub-district size by metro size

- **Enclaves.** Before cells are drawn, an incorporated town whose outside neighbours are all core-city tracts (or tracts of other such towns, found to a fixed point) is an enclave. It takes the core's frame and joins the core cell, whole. In the pilot only Oklahoma City has them: Bethany, Yukon, Warr Acres, The Village and Nichols Hills join the north core district and Mustang the south one. Warr Acres, split in v2, is whole.
- **Sub-district tiers** (`SD_TIERS`). Metros of 2.5M+ residents keep 150k-class sub-districts (175k cut, 80–250k at 3:1, whole up to 1.25 × 250k). Smaller metros get 100k-class ones (115k cut, 55–170k, whole up to 1.25 × 170k), giving 3–4 sub-districts per district instead of 2. New York, Atlanta and Phoenix are unchanged. Las Vegas goes from 15 to 23 sub-districts (median 105k), Oklahoma City from 8 to 14 (median 92k).

| District compactness | Today | v2 | v3 |
|---|---|---|---|
| Las Vegas | 0.50 | 0.61 | 0.53 |
| Oklahoma City | 0.60 | 0.58 | 0.59 |

Las Vegas settles into 7 districts instead of 8, so the scattered outlying district (Mesquite, Laughlin, Moapa, Boulder City; 0.06 in v2 too) carries 401k with part of Sunrise Manor. Proposed before going national: attach each outlying town to the nearest district it touches by road and record it as a shape exception (Pinal County in Phoenix has the same cause).

## National run (2026-12-11): all 111 metros, outlying towns

`python3 regions/pilot/pilot_redraw.py --cache <cache> --metros all`. The build re-executes itself with `PYTHONHASHSEED=0`, so runs are reproducible (set order decides ties).

**Outlying towns.** A sub-district under `OUTLYING_MAX` (60k at 3:1), under 25% urban or dense suburb, whose centre is over `OUTLYING_KM` (25 km) from every urban-majority sub-district or whose own compactness is under 0.1, sits out the district build (as do small sub-districts reached only through outlying ones; at most 20% of a frame's activity). Afterwards each joins the touching district whose nearest sub-district is closest, a district with room first, closest towns first so chains attach in order. They are listed in `out/pilot_shape_exceptions.csv` (37 in 26 metros) and left out of compactness in every version compared.

**Fixes the first national run needed** (it left 45 districts under the floor, 9 over the ceiling and 76 areas in pieces):

- A principal city under the district floor is not a core (Lancaster, 55k).
- A core district that takes in hemmed-in leftovers and passes the ceiling is re-cut evenly with its sister core parts (El Paso, Fresno).
- `split_balanced` tries the cut points around the target on both axes and keeps the longer axis unless it misses by more than 15%.
- Only the largest connected built-up piece of a principal city is its core cell; detached parts (Houston's Kingwood, Clear Lake) go with their county and take the sub-metro around them.
- Every sub-metro is made contiguous: a cut-off part joins the sub-metro around it (Culver City once Los Angeles is kept whole).
- Community-area adjacency comes from each area's main connected piece, so stray water tracts placed by nearness do not link areas that do not touch. Fragments of sub-districts and districts move to a touching area in the frame; isolated leftovers join a touching district first.
- Sub-districts overfilled past the whole-town limit are re-cut; districts are re-cut after outlying towns join.
- Compactness weighs 8 (`W_COMPACT_D`) instead of 2 in the district merge: national district compactness 0.636 → 0.646 for 3 more towns split by districts.

**Results** (today → redrawn): community areas 10,843 → 13,778; subareas 1,623 → sub-districts 1,846; districts 409 → 544. Towns of 30k+ split by sub-districts 230 → 63, by districts 67 → 41. District compactness (population-weighted metro mean, settled land) 0.653 → 0.646; where the district count changes by at most one (23 metros with 3+ today) 0.686 → 0.670, as good or better in 11. Districts over the ceiling: 0. Under the floor: 9, all hemmed in (Southwest Fulton, two in Cook, Southeast Harris, Glendale, Southwest Los Angeles, West Memphis, Marin, Hernando). Areas joined only across water wider than 2 km: 39, of which five have 5k+ residents off the main piece (Gig Harbor peninsula, Queen Anne's County, a Puget Sound island, Jamestown RI, Sanibel FL). Names are provisional: 3,954 community areas, 24 sub-districts and 45 districts carry a number to tell repeats apart.

## Outputs

`regions/pilot/out/pilot_tracts.csv` (tract → community, sub-district, district, sub-metro), `pilot_areas.csv` (every area: residents, jobs, activity, urban and dense-suburb shares), `pilot_names.csv` (provisional names). IDs are pilot IDs (`<cbsa>-P<district>-<sub-district>-<community>`), not release IDs.

## Geography release 3.0 (2026-12-11): the redraw installed

The owner accepted the national run's trade-off (slightly less compact districts in exchange for whole towns) and asked for the naming review, the downstream rebuild and a release.

**Two fixes before install.**
- *Principal cities and sub-metros.* Keeping every principal city whole put all of Los Angeles city in one 4.8M sub-metro (Chicago and Houston likewise). A principal city with at least one district target of activity now follows the curated sub-metro lines (`subregion_plan.csv`, release 2.1) instead of being unified across them; a sub-metro left with one district of at least twice the floor is split in two. Result: 93 of 95 sub-metros keep their 2.1 IDs; district compactness 0.649 (2.2: 0.653).
- *Water-only community areas.* Three zero-resident areas with no land shape were merged into the nearest area of their sub-district.

**Finalising** (`regions/pilot/geo30.py`): community areas that cross a county line are split at it; empty slivers move to a touching area (islands to the nearest inhabited tract of their county). Release IDs replace pilot IDs: a district, sub-metro, unit piece or community area that keeps 90% of a 2.2 area's residents both ways keeps its ID, otherwise it takes the next unused number (`metro_registry.csv`, from the 2.2 snapshot in `regions/pilot/base22/`). Sub-districts are new: `<cbsa>-SD<nnn>`. Outputs `out/geo30_tracts.csv`, `out/geo30_matches.csv`.

**Names** (`regions/pilot/names30.py`): kept areas keep their 2.2 names. New districts (466) and all 1,844 sub-districts were named by a local review, metro by metro, from briefs (`out/briefs30/`: towns, neighbourhoods, landmarks, neighbouring names), with a second pass over the nine metros changed by the sub-metro fix; overrides in `out/names30_review.csv` (2,304 rows). Community areas take their 2.2 name when kept, "Name (Compass)" when part of one, the town name when they are a whole town, or "A & B" from the areas they are drawn on (44 characters at most); repeats in a metro get a compass point, then a number (2 left).

**Install** (`regions/pieces/release30.py`, then `--names` and `--pops`): atlas units become county × district (a county in one district is one unit, a cut county is pieces `<county>-<nn>`); pieces crosswalk, registry and summary; the sub-district layer is written into the subarea files (`crosswalk_tract_subarea.csv`, `subareas_summary.csv` with `district_id` and `units`; a sub-district can span units, so keys are per sub-district × unit part); community crosswalk, summary and shapes; the metros files (districts with `subdistricts` and `outlying_towns`, sub-metros, registry, names, `district_blocks.csv`, `subregion_plan.csv`, shapes) and the new `crosswalk_subdistrict_metro.csv`. `check_pieces.py` and `check_metros.py` gained a 3.0 mode (sub-district nesting and sizes; districts under 1.0M and at least 150k unless a size exception; island notes). Frozen as pieces release 3.0 (`regions/pieces/releases/3.0/`): 38,438 tracts changed piece since 2.2.

**Result.** 3,553 atlas units (3,055 whole counties, 498 pieces; 167 counties cut); 1,844 sub-districts (median 114k residents; 172 span two units); 551 districts (546 outside Puerto Rico; median 400k; 13 size exceptions); 95 sub-metros; 13,736 community areas (median 15.7k residents; 405 special land-use areas). Checks: all pass; notes for Galveston & Brazoria (one district in its sub-metro) and three island districts (Sanibel, Vashon, a Puget Sound island).

**Downstream.** Units, the 2010 tract mapping, keys (unit, sub-district part, community), QCEW and BEA, indicators and community files are rebuilt on 3.0. Pillar and context files are moved, not rebuilt (`regions/pillars/move30.py`): values of re-cut units and of sub-districts are shared from the 2.2 areas (subareas where a file has them, else units) to tracts by LODES jobs (pillars) or residents (context views), and summed; unchanged units keep their rows exactly; totals are checked within 0.2%. These values are modelled and say so in the pillar notes. Economic Base is rebuilt from the data files. (Migration flows are county to county, so nothing below counties moves.)

**Viewer.** The Metro Viewer's subarea level is now **Sub-districts**: every metro has them, each nests in a district, and the level's colours and grouping follow districts.

**Published** as atlas v268–v269 (2026-12-11; two publishes, since the changed files were 108 MB). Checks: `check_pieces.py`, `check_metros.py`, `check_indicators.py` and the app's 32 checks pass; 38 of 38 page tests at 1440 and 390 px. Links to unit IDs that 3.0 retired (for example `#professional-unit-06037-06`, the old Downtown LA piece) open the level without a selection; `regions/pieces/release30_map.csv` maps every 2.2 unit, subarea and community area to its 3.0 areas with residents.

## Coherence run (2026-12-11): candidate 3.1, bottom-up, for review

Owner's brief: "a local coherence run, including a naming check. PUMAs may provide a weak signal for local groupings. Allow loosened parity between units in favor of geographic coherence, build bottom-up."

**Method** (`regions/pilot/coherence31.py`). The 3.0 community areas, cells (frame, state, county or principal city with its enclaves) and 2.1 sub-metros stay. Sub-districts are merged from community areas and districts from sub-districts: the touching pair of least cost first, while one side is under the level's target; above the floor only pairs of cost under 1.25 merge. Cost: size (0.6 × A / T), town line 1.0, county line 1.0, PUMAs not shared 0.5 × (1 − overlap of activity in common 2020 PUMAs), settlement mix 1.0 × difference in urban share, compactness lost (3 sub-districts, 6 districts). Two groups each holding 2,000+ residents of a town that fits the level merge first. Sizes: sub-districts 60–300k (metros of 2.5M+) or 40–210k; districts max(150k, 0.5 T) to min(950k, 1.6 T). No core is cut top-down.

**Rules added after the local review** (rings round core cities were its main finding): a merge is refused when the result's activity centre falls on a tract outside it with none of its own tracts within 0.5 km (`HOLE_KM`), or when its shape on full land falls under 0.20 / 0.15 and is clearly worse than both parts; round each principal city of 100k+, two pieces more than 75° (sub-districts) or 100° (districts) apart in direction and both within 40 km do not merge; a district left a ring by the forced steps is cut in two balanced sectors. Outlying towns as in 3.0.

**Local review.** Six reviewers read every metro (briefs `out31/briefs/`, instructions `out31/review/INSTRUCTIONS.md`): names for new areas, a check of every name, and incoherent groupings with concrete moves. Results (`out31/review/group1-6.csv`) were carried to the final run by `carry31.py` (90% two-way matching; community renames as they are; moves mapped through their target) and applied by `apply31.py` (a move needs the areas to touch, both sides to stay in one piece, the same sub-metro and sizes in band); a second naming pass named the 474 areas the carry left unnamed (`out31c/review/group_names2*.csv`).

**Result** (`out31c/final/`: `tracts31.csv`, `names31.csv`, `flags31.csv`, `log31.csv`, `eval31.csv`): 2,150 sub-districts and 546 districts (1,844 and 546 in 3.0). Against 3.0: rings and crescents (activity centre outside the area) 98 → 6 sub-districts, 39 → 3 districts; towns of 30k+ split 85 → 78 by sub-districts, 55 → 48 by districts; compactness 0.668 → 0.699 and 0.639 → 0.651; share of each PUMA in one area 0.71 → 0.76 and 0.91 → 0.94; size spread (CV) 0.31 → 0.36 and 0.20 → 0.27; districts under the floor 20 (10 in 3.0). 1,441 community areas renamed; 107 moves applied, 98 not (kept as flags, 210 flags in all). 486 sub-districts and 156 districts keep their 3.0 ID. Review page: "Coherence run review" artifact. Not released.

**Floors 20% lower (owner's call, 2026-12-11).** Compared on fresh runs (`floors31.py`): floors −20% (districts max(120k, 0.4 T), sub-districts 50k / 35k) gave 611 districts; −35% gave 740 (median 280k), too fine. Adopted: floors −20% with the coherent-merge threshold raised from 1.25 to 1.75, which keeps sub-districts at 2,153. Rerun `out31d`; names carried from the reviewed run (`carry31.py` with `NAMES_FROM=out31c/final`), moves carried from the review, 756 changed areas named in a third pass (`out31d/review/group_names3*.csv`) and two district names corrected (`group_zfixes.csv`). Final (`out31d/final/`): 2,153 sub-districts, 605 districts (82 under 200k); against 3.0: rings 98 → 5 and 39 → 1, towns split 85 → 76 and 55 → 44, compactness 0.668 → 0.706 and 0.639 → 0.652, PUMA kept 0.71 → 0.76 and 0.91 → 0.93, size spread 0.31 → 0.43 and 0.20 → 0.31; 12 districts under their floor (3.0: 10), none over the ceiling, every sub-metro with two or more districts; 480 sub-districts and 144 districts keep their 3.0 ID. Review page updated. Not released.

## Geography release 3.1 (2026-12-11): the coherence run installed

The owner asked for the floors −20% candidate (`out31d/final/`) to be released as 3.1, through the same install and rebuild as 3.0.

**Inputs** (`regions/pilot/prep31.py`, run by `install31.sh`): the candidate's tracts and names become the installer's inputs in `out31r/` (same format as `out/geo30_*`). IDs: a sub-district or district that keeps 90% of a 3.0 area's residents both ways keeps its ID, otherwise the next unused (`SD` numbers after the 3.0 maximum, districts after the registry maximum); sub-metros and community areas keep theirs. County codes come from the 3.0 tract file (Connecticut's planning regions, not the old county codes). Repairs: an empty water tract in Alexandria that would have been its own piece moves into a touching area of its county; sub-districts lying in a sub-metro other than their district's (from outlying-town attachment in the coherence run: Columbia County OR, Wilson County TX, one in the Philadelphia metro) move to a touching district of their own sub-metro, as do detached parts; community-level fragments under 15k cut off from their area move to the touching area.

**Install** (`install31.sh`): prep31 → `release30.py` with `GEO_VERSION=3.1 PILOT_OUT=out31r` (limits: districts 120k / 0.4 T to 950k / 1.6 T) → `--names` → demographics, shapes → `release.py --version 3.1` (frozen in `regions/pieces/releases/3.1/`, 34,047 tracts changed piece since 3.0; `release31_map.csv` maps every 3.0 unit, sub-district and community area to its 3.1 areas) → `build_units.py` → `--pops` → `check_metros.py`. A kept piece whose anchor tract left it takes its most populous tract as anchor. `check_metros.py`: districts at least 100k from 3.1; island groups of several community areas, each under 15k, are a note, not a failure (Santa Catalina in the San Pedro district).

**Result.** 3,558 atlas units (3,056 whole counties, 502 pieces of 166 counties); 2,153 sub-districts (median 101k residents; 141 span two or more units); 610 districts (605 outside Puerto Rico); 95 sub-metros; 13,736 community areas. Checks: `check_pieces.py` and `check_metros.py` pass, with island notes for three districts.

**Downstream** as in 3.0: units, 2010 tract mapping, keys (144 key files; 2,153 sub-districts in 2,332 unit parts; 13,736 community areas), QCEW and BEA (sum checks 0 failed), indicators (`check_indicators.py` ok), community files. Pillar and context files are moved from 3.0 (`move30.py` with `OLD_RELEASE=3.0 NEW_RELEASE=3.1`, old units from `regions/pilot/base30/`). Change in the move: a file's sub-district rows need not add up exactly to its unit rows (environment and finance were 1–2% apart), so the shares of each old unit are now rescaled field by field to that unit's own totals, and points are reset to the sum of their components; totals match within 2e-7. Re-cut units' housing medians are dropped before the level medians are recomputed. Economic Base, the list places, atlas geography and place shapes are rebuilt.

**Published** as atlas v270–v271 (2026-12-11; two publishes, 110 MB changed). The app's 32 checks pass; 38 of 38 page tests at 1440 and 390 px (three routes moved to 3.1 units: `06037-48` Downtown LA & Boyle Heights, `06037-03`, `48201-27` Houston: Downtown); the Metro Viewer's sub-district level checked in a browser with no console errors.

## Geography release 3.2 (2026-12-12): the review flags fixed

The owner asked for the 205 flags left open by the 3.1 local review to be fixed.

**Tool** (`regions/pilot/fix32.py`). The flags (`out31d/final/flags31.csv`) were carried to 3.1 release IDs (`out32/flags32.csv`, F001–F205; the reviewers' prose keeps the first run's IDs, so fixes go by place names). Edits are rows of `flag, op, a, b, name, note`, with ops `move_c`, `move_sd`, `new_sd`, `new_d`, `merge_sd`, `merge_d`, `move_t`, `new_c`, `rename` and `resolve` (no change, with a reason). `show` lists a metro's districts, sub-districts and community areas with residents, activity, centre, county, places and touching areas; `check` applies edits to a copy and reports every problem, marking those already in 3.1: an area in more than one piece (water gaps under 2 km bridged; island parts under 15k are notes), a community area across a county line, nesting, sizes by activity (sub-districts 50–300k or 35–210k, districts max(120k, 0.4 T) to min(950k, 1.6 T)), and names (unique in the metro, at most 44 characters).

**Fixes.** The 35 rejected moves whose area was already in its target were closed automatically (`out32/edits/auto.csv`). Five agents, each with a fifth of the metros, wrote the other edits (`out32/edits/group1-5.csv`, instructions in `out32/edits/INSTRUCTIONS.md`), each finishing with no new problem. 446 edits in all: 123 flags fixed (123 community moves, 24 sub-district moves, 13 new sub-districts, 6 new districts, 5 sub-district and 1 district merges, 17 tract moves, 3 new community areas, 175 renames) and 82 closed without change (already fixed by 3.1 or a sibling edit, or declined because every fix broke a size band or contiguity; each has its reason). Examples: Bakersfield's East Kern (Ridgecrest, Rosamond, Tehachapi) becomes its own district apart from the valley towns; Tucson's ring sub-district is split west/east; Fairfield joins Bessemer instead of Hoover; Co-op City joins Wakefield; Irvington stands alone; Uptown & Edgewater join Lake View; Louisville's East End, Licking County & Reynoldsburg, Owasso-Claremore and Carbon & Nazareth become districts; Charleston, Dallas and Austin placeholder community names are replaced. Three tract moves that crossed a county line were redone as community areas of their own county (Ute Pass & Cascade, Dublin's Delaware County part, Lake Oswego's Multnomah tract), and the county check was added.

**Install** (`install32.sh`: `prep32.py`, which writes the edits in the candidate format and runs `prep31.py` with `IN_DIR=out32/final OUT_DIR=out32r BASE_GEO=out31r/geo30_tracts.csv`, then `release30.py` with `GEO_VERSION=3.2`, release, units, pops, `check_metros.py`; the script now stops if the release is not written). New IDs: 13 sub-districts and 6 districts after the highest numbers. Frozen as pieces release 3.2 (`regions/pieces/releases/3.2/`, 3,794 tracts changed piece since 3.1; `release32_map.csv`). Result: 3,570 atlas units (3,052 whole counties, 518 pieces of 170 counties; 98 units re-cut), 2,156 sub-districts, 615 districts (610 outside Puerto Rico), 95 sub-metros, 13,737 community areas. All checks pass.

**Downstream** as in 3.1, with the pillar move from 3.1 (`move30.py`, `OLD_RELEASE=3.1 NEW_RELEASE=3.2`, old units from `regions/pilot/base31/`; totals within 7e-8). **Published** as atlas v272–v273 (2026-12-12; 110 MB in two publishes). The app's 32 checks pass; 38 of 38 page tests at 1440 and 390 px; the Metro Viewer checked in a browser (Bakersfield districts, Tucson sub-districts) with no console errors.

## Geography release 3.3 (2026-12-13): the Los Angeles review

The owner reviewed the Los Angeles metro (Los Angeles and Orange counties) on a review page (`regions/pilot/la_review/`, published as a private artifact with a notes store) in three rounds: districts D34 (Westside), D83 (Northeast LA) and D84 (San Gabriel Valley) were too irregular, D88 (Northeast San Fernando Valley) belonged with the Valley, the Westside/South Bay, Central LA/Eastside and San Gabriel Valley sub-metros needed regrouping, Malibu, Pacific Palisades and Brentwood were proposed for the Westside, and Venice offered in exchange. The owner left the Malibu choice to us: Pacific Palisades and Brentwood (Los Angeles city neighbourhoods that look to the Westside) moved; Malibu and Topanga stay with Calabasas, Agoura Hills and Westlake Village, the Las Virgenes-Malibu Council of Governments, which also gives the more compact shapes (Polsby-Popper, EPSG:3310: Westside 0.14 against 0.09 with Malibu, West Valley 0.19 against 0.18). Venice could not leave alone (it shares a sub-district with Mar Vista and Palms, and moving that cuts Culver City off from the Westside), so Westchester, Playa Vista and LAX moved to the South Bay instead.

**Edits** (`regions/pilot/fix33.py`, a copy of `fix32.py` on the 3.2 release with a new op `move_d` that moves a district to another sub-metro; `out33/edits/la.csv`, 34 rows, LA1–LA8; `check` found no new problem):
- Three community areas rebuilt from tracts, because "Calabasas & Westlake Village (West)" was half Malibu: Malibu & Topanga (22k), Agoura Hills & Westlake Village (29k), Calabasas & Hidden Hills (28k).
- New sub-districts: Los Angeles: Pacific Palisades & Brentwood (58k, to the Westside), Los Angeles: Westchester, Playa Vista & LAX (70k, to the South Bay); Malibu, Calabasas & Agoura Hills (79k) stays in the West Valley; the old sub-district becomes Los Angeles: Venice, Mar Vista & Palms.
- Districts: Westside & Beverly Hills (592k); Hollywood & Mid-City (new, 385k); Glendale & Northeast LA; Downtown, Boyle Heights & East LA; Pasadena & the Foothill Cities; West San Gabriel Valley; West Covina, Baldwin Park & Diamond Bar; South Bay & Westchester (427k); West Valley, Malibu & Calabasas (610k); Santa Clarita split from Antelope Valley (new).
- Sub-metros: Northeast San Fernando Valley joins the San Fernando Valley (1.68M); East LA, Montebello and Pico Rivera move to Central LA & Eastside; Santa Clarita & Antelope Valley (684k, two districts) stays a sub-metro under 1M, as flagged on the review page. Orange County, South LA and Long Beach & Gateway Cities are unchanged.
- Community renames in Westchester, including the placeholder "Westchester & Playa Del Rey (West, East)".

**Install** (`install33.sh`: `prep33.py` with `IN_DIR=out33/final OUT_DIR=out33r BASE_GEO=out32r/geo30_tracts.csv`, then `release30.py` with `GEO_VERSION=3.3`, release, units, pops, `check_metros.py`). 561 tracts changed, all in the Los Angeles metro. New IDs: districts D98 (Antelope Valley) and D99 (Hollywood & Mid-City), sub-districts SD148 and SD149. Frozen as pieces release 3.3 (`regions/pieces/releases/3.3/`, 1,091 tracts changed piece since 3.2): Los Angeles County's pieces 06037-49 to 06037-58 are new, 06037-48 is gone (Downtown is now 06037-52) and 06037-03 is re-cut; 11 units re-cut. Result: 3,572 atlas units (3,052 whole counties, 520 pieces of 170 counties), 2,158 sub-districts, 617 districts (612 outside Puerto Rico), 95 sub-metros, 13,736 community areas. All checks pass. A kept piece ID keeps its registry name, so 06037-03, which lost Brentwood, was renamed West Valley, Malibu & Calabasas in the live files after the freeze; the frozen 3.3 copy keeps "West Valley, Calabasas & Brentwood", since releases are never overwritten.

**Downstream** as in 3.2, with the pillar move from 3.2 (`move30.py`, `OLD_RELEASE=3.2 NEW_RELEASE=3.3`, old units from `regions/pilot/base32/`; totals within 2e-8), and the builders added since 3.2 rerun on the new units: Global connections (`build_global.py`), momentum (`build_momentum.py`) and the outcome measures (`build_outcomes.py`).

**Checks.** QCEW and BEA sum checks 0 failed; indicator checks pass (additivity, ACS); the app's 33 checks pass; 59 of 59 page tests at 1440 and 390 px (the routes that opened piece 06037-48 now open 06037-52, Downtown). **Published** as atlas v282–v283 (2026-12-13; 165 files, 114 MB in two publishes, after confirming the live files still matched v281).


## Geography release 3.3.1 (2026-12-19): names from the naming review

Names only; no boundary moved (0 tracts changed piece since 3.3). Source: the naming review of 2026-12-19 (`docs/reviews/2026-12-19/naming.md`, `naming_proposals.csv`, 292 proposals). Built by `regions/pilot/names34.py` (`build` writes `regions/pilot/out34/renames34.csv`, one row per rename with its old name and source; `apply` writes them):
- **Taken from the review**: every high-confidence proposal and the medium and low ones vetted in the script (`SKIP` lists the 9 not taken, with reasons; `OVERRIDES` the 9 changed, mostly where a proposal collided with a sibling's name). "[local review]" placeholders were never taken.
- **Rules** for what the review counted but did not list: numbered and repeated compass names in a community name ("Maryvale (West 2)", "Syracuse (North, North)") get the first free suffix from the area's position (its side of the sibling holding the plain direction, then Far/Inner, then its 8-point direction from the family's centroid); only the faulty member is renamed. "A & B (Dir)" community areas holding residents of only some of the towns named drop the absent towns (and the compass word when the shorter name is then alone in the metro): "Wrentham & Plainville (South)" becomes "Plainville". Township lists keep "Township(s)".
- **Mojibake** fixed in names and in the `places` column ("Piñon Hills", "La Cañada Flintridge"); the cause was `build_community_areas.py` reading the UTF-8 gazetteers as Latin-1 (now read as UTF-8).

343 renames: 262 community areas, 17 sub-districts, 7 districts, 1 sub-metro, 43 county pieces, 13 business centres and employment districts. Examples: piece 06075-03 "East Oakland & Alameda" is Treasure Island; 48167-02 is Bolivar Peninsula; the two North Charleston units carry their county; "Forsyth & Stokes Counties" is Winston-Salem, Forsyth & Stokes; "Mecklenburg" is Charlotte & Mecklenburg; "Boise City" is Boise in 13 names; "College Boulevard & Sprint Campus" is College Boulevard Corridor; the Tampa hospital and stadium are named once each. Left: 37 community names over 44 characters (most are NYC and Boston official names with a bracket), 2 Bedford-Stuyvesant names with two brackets, the 18 pieces named like a sub-district they hold under half of (most are the county part of the town), the community-area IDs equal to piece IDs (L7), and the review's wider count of community areas citing a town only weakly (no place-majority tract).

**Install**: `names34.py apply`, then `release30.py --names` with `PILOT_OUT=out34r GEO_VERSION=3.3` (piece names from the registry, not recomputed), `VERSION` 3.3.1, `release.py --version 3.3.1`, `build_units.py` (units take piece names from the frozen release), `release30.py --pops`, `check_metros.py`. Dense-centre names were changed in `metros/job_centre_names.csv` and copied into `metros/job_centres.*` and the typology outputs by name (a rerun of the centre build would give the same); map layers rebuilt (`build_map_layers.py --typologies-only`). Downstream: indicators (checks pass: additivity, ACS, consistency) and community files rebuilt; in the frozen app files (`atlas_app/frozen/data/geo/units.json`, `data/places/districts|subregions|subareas.geojson`) only the names were replaced, so their keys and outlines are unchanged, and `regions/atlas/us_units.geojson` took the 43 piece names.

**Checks.** `check_metros.py` ok; typology checks ok; no duplicate community name within a metro; the app's 33 checks pass; 70 of 70 page tests at 1440 and 390 px. **Published** as atlas v293–v295 (2026-12-19; 95 files, 62 MB in three publishes, after confirming the live files still matched v292).


## Geography release 3.4 (2026-12-20): the local-geography review

Source: the local-geography review of 2026-12-19 (`docs/reviews/2026-12-19/geography.md`). Four agents wrote edit files for separate sets of metros under one brief (`regions/pilot/out35/BRIEF.md`), checked with `fix34.py` (a copy of `fix33.py` on the 3.3.1 base; its `check` now finds the metros an edit touches from tract and community IDs too): `a_cores.csv` (19 rows: Denver, Indianapolis, Austin), `b_rings.csv` (80: Bakersfield, Springfield MO, Lexington, Madison, Little Rock, San Antonio, Seattle, Kansas City), `c_specific.csv` (70: 23 metros) and `d_towns.csv` (154: towns and special sites in the other metros). Together: 323 edits in 66 metros, 0 edit errors.

**What changed**
- **Horseshoes (H4):** Denver is two sector districts (north: Downtown, Park Hill & Montbello; south: Wash Park, Hampden & Harvey Park) instead of a lone downtown district wrapped by a 596k horseshoe; Indianapolis has compact north, west, south and east sectors round Central Indianapolis (now two sub-districts); Austin's horseshoe is split into a west district (Lake Travis, Oak Hill & West Austin) and a south district (South Austin, Montopolis & Del Valle), and Central Austin has two sub-districts.
- **Rings and split cores (H5, M1):** Bakersfield's ring is gone (Oildale and East Niles with the core, which is cut west/east; Shafter and Taft join Delano & Wasco); Springfield MO pairs north (Bolivar, Marshfield, Willard) and south (Nixa, Ozark, Republic) and its city is whole in two sub-districts; Lexington-Fayette, Madison and Little Rock are each one core district; San Antonio's Medina & Bandera district and Boerne are regrouped; Gig Harbor joins Tacoma; Kansas City's Northland (Platte and Clay) is one district and the Kansas side another.
- **Specific fixes:** stray tracts moved (Columbus, Charlotte, Los Angeles, Toledo, Virginia Beach, Fresno; one Fairfax tract declined, it touches nothing in its county); Brunswick MD reattached; Lakewood OH whole; Decatur GA out of Atlanta; Wauwatosa out of the City of Milwaukee district; Grand Prairie with Best Southwest; South Salt Lake, Garden City ID and Mustang moved; Downtown Houston and the UMD campus are ordinary areas; Micco and Lake Darby merged; Scottsdale, St. Petersburg and Albuquerque sub-districts resized; Pearland, Franklin, Murfreesboro, Denton and North Port made whole where they touch.
- **Towns and special sites:** about 40 small towns re-formed as one community area (Twentynine Palms, Auburn Hills, Moon Township, Erlanger, Clayton, De Witt, Rockaway, Westminster MD and others); 31 resolved with a reason (over 35k with their CDPs, parts that do not touch, or a neighbour left under 10k); split special sites merged (Navy Yard, North Shore Riverfront, Castle Island, West Roxbury Cemeteries, Ford World HQ, GM Factory Zero); residents moved out of Port Newark and the Provo industrial area.

**Left, accepted:** Lexington's two outer districts are under the 120k floor (117k and 80k), since Fayette is ringed by six small counties; Tacoma & Gig Harbor is in pieces joined by the Narrows Bridge (plus the Vashon and Fox Island islands); one empty island tract in a Los Angeles sub-district.

**Install** (`install35.sh`: `prep35.py`, `release30.py` with `GEO_VERSION=3.4 PILOT_OUT=out35r`, release, units, pops, `check_metros.py`, all ok). 737 tracts changed district, 394 sub-district, 186 community area. Frozen as pieces release 3.4. Result: 3,568 atlas units (3,058 whole counties, 510 pieces of 164 counties), 2,158 sub-districts, 619 districts (614 outside Puerto Rico), 95 sub-metros, 13,681 community areas.

**Downstream** as in 3.3: keys, QCEW and BEA (sum checks 0 failed), pillar move from 3.3.1 (`move30.py`, `OLD_RELEASE=3.3.1 NEW_RELEASE=3.4`, old units in `regions/pilot/base331/`; 55 re-cut units; totals within 4e-8), Global connections, momentum, typology types (`make types`), indicators (checks pass: additivity, ACS, consistency), community files, Economic Base, outcomes, mobility, list places, the atlas geography (whole `units.json`, so its keys are current again) and the Metro Viewer outlines, and `us_units.geojson`.

**Checks.** The app's 33 checks pass; 70 of 70 page tests at 1440 and 390 px; Denver and Indianapolis districts checked by eye in the Metro Viewer. **Published** as atlas v296–v300 (2026-12-20; 166 files, 116 MB in five publishes; the publish service confirmed no live file had changed since v295).

## Geography release 3.5 (2026-12-20): New York review, separation rule, sub-metro floor splits

Source: the New York review (`regions/pilot/ny_review/`, review page with the owner's verdict: Brooklyn **redraw**,
names **all**), the separation rule and the 11 floor splits (both sections above). Edits in `regions/pilot/out36/edits/`
(`a_separation.csv` 20, `b_newyork.csv` 660, `c_floor.csv` 23), checked and applied by `fix36.py` (703 edits, 0 errors,
0 new problems in 16 metros).

**What changed**
- **New York:** Brooklyn's sub-districts redrawn into 20 culturally and politically coherent ones in 7 districts
  (vote spread inside sub-districts 26.4 to 15.4 points, income spread 0.289 to 0.244); oversized districts split
  (Queens 6, Bronx 3, Nassau 3, Middlesex 2); small fixes; 595 community areas renamed from compass-suffix names to
  local neighbourhood names (355 flagged in the review for a local check, all taken on the owner's verdict).
- **Separation rule:** seven new single-district sub-metros (Staten Island, Clark County & Vancouver, Northwest Indiana,
  Wilmington/New Castle & Cecil, District of Columbia, Southeast New Hampshire, York & Lancaster).
- **Floor splits:** 11 sub-metros split with parts of 450k+ (Baltimore City, St. Louis City & North County, Oakland/
  Berkeley & Alameda, Seattle, Cobb County, South Macomb, Loudoun & Jefferson, Seminole County, Westside, Central
  Phoenix & Tempe, Ocean County).

**Install** (`install36.sh`: `prep36.py`, `release30.py` with `GEO_VERSION=3.5 PILOT_OUT=out36r`, release, units, pops,
`check_metros.py`, all ok; `check_metros.py`'s natural sub-metro range now starts at 450k). Frozen as pieces release
3.5. Result: 110 sub-metros, 627 districts (624 outside Puerto Rico), 2,166 sub-districts, 13,681 community areas,
3,576 atlas units (519 county pieces).

**Downstream** as in 3.4: keys, QCEW and BEA (sum checks 0 failed), pillar move from 3.4 (`move30.py`,
`OLD_RELEASE=3.4 NEW_RELEASE=3.5`, old units in `regions/pilot/base34/`; 23 re-cut units; totals within 3e-8),
indicators (checks pass), Global connections, momentum, typologies, community files, housing levels, outcomes,
mobility, list places, atlas geography and places, search index.

**Checks.** All 33 app checks pass; 72 of 72 page tests at 1440 and 390 px; Brooklyn, Staten Island, Seattle and Washington checked by eye in the Metro Viewer. **Published** as atlas v304–v308 (2026-12-20; 167 files, 117 MB in five publishes, code last).

## Geography release 3.6 (2026-12-20): the Los Angeles review

Source: the metro-by-metro review of Los Angeles (`regions/pilot/la_review2/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/8Yn5YfZEdesQmV6bW2FGgV). The owner's answers to the first pass: Orange County
into three sub-metros, Newport Beach (with Costa Mesa) to a Coast district, split Glendale from Northeast LA, revise
as needed, run the name check, West LA as a sub-metro; verdict on the page: take the draft with the **West LA**
sub-metro and all proposed names. Edits in `regions/pilot/out37/edits/a_losangeles.csv` (`la_review2/to_edits.py`),
checked and applied by `fix37.py` (728 edits, 0 errors, 0 new problems).

**What changed**
- **Orange County in three sub-metros:** North Orange County (Anaheim & Orange; Fullerton, Brea & Yorba Linda; 859k),
  Central Orange County & the Coast (Santa Ana; Garden Grove, Westminster & Buena Park; Huntington Beach, Costa Mesa &
  Newport; 1.26M) and South Orange County (1.03M). Anaheim stays whole; Costa Mesa & Newport Beach (191k, the metro's
  only district under the floor) joins Huntington Beach and Fountain Valley.
- **Glendale split from Northeast LA:** Glendale & Burbank with Pasadena & the Foothill Cities as a new sub-metro,
  Glendale, Burbank & Pasadena (701k); Silver Lake, Echo Park, Los Feliz, Atwater Village, Highland Park and Eagle
  Rock as an Eastside district (Silver Lake, Echo Park & Northeast LA, 283k); Westlake stays with Koreatown.
- **West Los Angeles:** the Westside (one district) with Hollywood & Mid-City, a 945k sub-metro of two districts;
  Central LA & Eastside 1.18M.
- **Fixes:** West Hollywood with Hollywood, Beverly Hills with Bel Air & Westwood (the 65k sub-district they shared had
  the metro's widest vote spread), Culver City with Venice, Mar Vista & Palms (under the 50k floor), the Irvine
  Business Complex (22k) with Irvine South, and Great Park, Northwood and Woodbury to Irvine's northern sub-district
  (keeping Irvine South under 300k).
- **Names:** 688 of the 706 compass-style community names replaced by six naming agents (447 flagged for a local
  check), e.g. Belmont Shore & Naples, Bixby Knolls, Walteria & Hollywood Riviera, Turtle Rock, Woodbridge (South Lake),
  El Modena, Downtown Costa Mesa; several current labels found on the wrong areas were moved.

**Install** (`install37.sh`: `prep37.py`, `release30.py` with `GEO_VERSION=3.6 PILOT_OUT=out37r`, release, units,
pops, `check_metros.py`, all ok). 835 tracts changed piece; frozen as pieces release 3.6. Result: 112 sub-metros,
629 districts (626 outside Puerto Rico), 2,164 sub-districts, 13,681 community areas, 3,578 atlas units (521 pieces).

**Downstream** as in 3.5, with the pillar move from 3.5 (`OLD_RELEASE=3.5 NEW_RELEASE=3.6`, old units in
`regions/pilot/base35/`); all sum checks pass, 10 re-cut units, totals within 1.2e-8. District IDs reach D100 in Los Angeles, so the Metro Viewer's district number now reads the whole trailing number (it took the last two digits). **Checks.** All 33 app checks pass; 72 of 72 page tests at 1440 and 390 px; Los Angeles checked by eye in the Metro Viewer. **Published** as atlas v309–v313 (2026-12-21; 167 files, 117 MB in five publishes, code last).

## Geography release 3.7 (2026-12-21): the Chicago review

Source: the metro-by-metro review of Chicago (`regions/pilot/chi_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/Uwxdd4U1MCqBFoZcfWBDFr). The owner's answers to the first pass: move a city
neighbourhood that sits in a suburban unit to the city unless its character matches the adjacent suburbs better than
the adjacent city neighbourhoods; split the large districts; split the Southland and see where the North and West Sides
stand afterwards; run the name pass. After two drafts (compactness of the North/West sub-metros and the Will County
crescent) and a comparison of three-, four- and five-way inner layouts, the owner chose five-way **D** and saved the
verdict "draft, five, all names" with the note "check sub-districts and districts and adjust new sub-metro model
accordingly". Edits in `regions/pilot/out38/edits/a_chicago.csv` (`chi_review/to_edits.py`), checked and applied by
`fix38.py` (399 edits, 0 errors, 0 new problems).

**What changed**
- **Character test:** Rogers Park and West Ridge (closer to their city neighbours) move from the North Shore into the
  city; Mount Greenwood stays with Oak Lawn (closer to the suburbs); Evergreen Park joins Oak Lawn & Chicago Ridge.
- **Nine sub-metros** (owner, 2026-12-21, after reviewing the five-way inner layout in the first 3.7 build, which was
  not published): sub-metros follow county lines and the city line. Northern Suburbs (Lake & McHenry; 1.04M),
  Western Suburbs (Elgin, Aurora & Fox Valley; Kendall, DeKalb & Grundy; 868k), Inner West Suburbs (DuPage: Naperville,
  Wheaton & Carol Stream; Downers Grove, Lombard & Elmhurst; 991k), Inner North Suburbs (Arlington Heights; Schaumburg;
  Evanston & the North Shore; 1.05M), Chicago: Loop & North Side (Downtown & West Town; Lake View & Logan Square; Far
  North Side; Northwest Side; 1.29M), Chicago: West Side, Cicero & Oak Park (951k), Chicago: South & Southwest Sides
  (1.11M), South & Southwest Suburbs (Joliet, Bolingbrook & New Lenox; Orland Park, Oak Lawn & Tinley Park; Harvey,
  Chicago Heights & Calumet City; 1.42M; the owner placed the Southland here rather than with the South Side) and
  Northwest Indiana (729k). Three cities stay whole across a county line: Elgin's Cook County edge (29k) with Kane,
  Naperville's Will County part (57k) with DuPage, and Grundy County (54k) with Kendall & DeKalb. Against the eleven of
  the first build: population-weighted compactness 0.46 (0.42), vote spread 25.2 points (22.2), income spread 0.313
  (0.290).
- **District splits:** Evanston, Skokie, Niles & the North Shore; Arlington Heights, Des Plaines & Wheeling; the city's
  Northwest/West and Southwest/South districts as above. Districts now run 268k–643k (was 292k–832k); the average
  vote spread inside districts falls from 21.1 to 17.3 points.
- **Sub-districts adjusted** (the verdict's note): Norwood Park, Dunning & O'Hare / Albany Park & North Park / Portage
  Park & Jefferson Park; West Ridge / Rogers Park; Chicago Lawn, West Lawn & Ashburn / Garfield Ridge & Clearing;
  Brighton Park & Gage Park / Pilsen & Little Village / Bridgeport & Back of the Yards; a Southeast Side sub-district;
  Gary apart from Griffith and Lake Station; Waukegan, Gurnee & Zion with a new Antioch, Fox Lake & Lake Villa
  sub-district (the old one was over 300k). University Park stays in Will (moving it cut the Will district's
  compactness from 0.44 to 0.30); O'Hare stays in the Northwest Side.
- **Names:** 342 of the 353 compass-style community names replaced by four naming agents (178 flagged for a local
  check), e.g. Wicker Park, Ukrainian Village, Gold Coast, Bucktown, Schorsch Village, Marquette Park, Hessville,
  Miller Beach & Downtown Gary; misplaced labels fixed (the real downtown Naperville, the Cathedral Area in Joliet).

**Install** (`install38.sh`: `prep38.py`, `release30.py` with `GEO_VERSION=3.7 PILOT_OUT=out38r`, release, units,
pops, `check_metros.py`, all ok). 1,280 tracts changed piece; frozen as pieces release 3.7. Result: 114 sub-metros,
634 districts (631 outside Puerto Rico), 2,172 sub-districts, 13,681 community areas, 3,583 atlas units (526 pieces).

**Downstream** as in 3.6, with the pillar move from 3.6 (`OLD_RELEASE=3.6 NEW_RELEASE=3.7`, old units in
`regions/pilot/base36/`); all sum checks pass (0 failures), 13 re-cut units, pillar totals within 8e-9; indicator checks pass. **Checks.** All 33 app checks pass; 72 of 72 page tests at 1440 and 390 px; Chicago checked by eye in the Metro Viewer (nine sub-metros as decided). The first build (five inner sub-metros, 116 in all) was replaced before publishing; release 3.7 was reinstalled with the nine. **Published** as atlas v314–v319 (2026-12-21; 167 files, 117 MB in six publishes, code last).

## Geography release 3.8 (2026-12-21): the Dallas–Fort Worth review

Source: the metro-by-metro review of Dallas–Fort Worth (`regions/pilot/dfw_review/`: diagnostics, draft builder,
naming pass, review page https://claude.ai/artifact/DemumbYENTdEKYMStr4JCm). The owner asked for all five proposals
of the first pass to be drafted ("Draft all five") and saved the verdict "draft, Grand Prairie with Best Southwest, all
names". Edits in `regions/pilot/out39/edits/a_dallas.csv` (`dfw_review/to_edits.py`), checked and applied by
`fix39.py` (385 edits, 0 errors, 0 new problems).

**What changed**
- **Nine sub-metros along county lines and the city line** (today five, 1.07M–2.66M): Dallas: Central & North
  (Downtown, North & East Dallas; Irving, Coppell & Farmers Branch; 1.11M), East Dallas County (Garland, Mesquite &
  Richardson; 634k), South Dallas County (Grand Prairie, Red Bird & Best Southwest; Dallas: Oak Cliff & Pleasant Grove;
  1.04M), Fort Worth (1.16M), Mid-Cities (Arlington, Mansfield & Crowley; Northeast Tarrant; 1.01M), Ellis, Kaufman,
  Rockwall & Hunt (714k) and Johnson, Parker & Wise (487k), the two halves of the old Outer Counties, which did not
  touch; Collin County (1.26M) and Denton County (1.07M) unchanged.
- **Cities whole:** Grand Prairie (211k) as one sub-district, with Best Southwest (Cedar Hill, Duncanville, DeSoto,
  Lancaster; the 200k district under the floor goes) and Red Bird; Richardson whole (its Collin County part, 41k, under
  the sub-district floor, rejoins); Farmers Branch (41k) with Addison & South Carrollton; Mansfield & Crowley with
  Arlington.
- **Fort Worth's core:** a Fort Worth: Downtown & Near Southside sub-district (88k: downtown, the Cultural District and
  West 7th, the Near Southside and Medical District), which sat in "Benbrook, White Settlement & West Fort Worth" and
  the South Side; Forest Hill moves from Mansfield to south Fort Worth.
- **Mixed sub-districts split:** Park Cities & Preston Hollow apart from Dallas: Northwest Dallas & Love Field (vote
  spread 28.7 → 17.0 and 10.6; two areas north of the Park Cities join Dallas: North Dallas); Denton: Downtown &
  Universities apart from Corinth & Greater Denton (31.9 → 14.6 and 14.1).
- **Names:** 341 of 345 compass-style or qualified community names replaced by five naming agents (260 flagged for a
  local check), plus six misplaced names fixed by hand: Downtown Fort Worth (was "Como & Ridglea Hills & Downtown Fort
  Worth"), Cultural District & Arlington Heights (was "Ridgmar"), Legacy & West Plano (was "Downtown Plano"), Las
  Colinas Urban Center (was "Downtown Irving"), CityLine & Galatyn Park (was "Downtown Richardson") and Lake Dallas &
  Hickory Creek (was "Lake Dallas & Corinth"). The Tarrant agent used the Fort Worth neighbourhood-association layer
  (`pieces/inputs/official/fort_worth__neighborhood_associations.geojson`) for names; it is not yet an official set.

**Install** (`install39.sh`: `prep39.py`, `release30.py` with `GEO_VERSION=3.8 PILOT_OUT=out39r`, release, units,
pops, `check_metros.py`, all ok). 356 tracts changed piece; frozen as pieces release 3.8. Result: 118 sub-metros,
633 districts (630 outside Puerto Rico), 2,172 sub-districts, 13,681 community areas, 3,584 atlas units (527 pieces).

**Downstream** as in 3.7, with the pillar move from 3.7 (`OLD_RELEASE=3.7 NEW_RELEASE=3.8`, old units in
`regions/pilot/base37/`); all sum checks pass (0 failures), 7 re-cut units, pillar totals within 1e-8; indicator checks pass. **Checks.** All 33 app checks pass; 72 of 72 page tests at 1440 and 390 px; Dallas–Fort Worth checked by eye in the Metro Viewer at sub-metro and district level. **Published** as atlas v320–v325 (2026-12-21; 167 files, 117 MB in six publishes, code last).

## Geography release 3.9 (2026-12-21): the Houston review

Source: the metro-by-metro review of Houston (`regions/pilot/hou_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/Sh7LrFb2YCtyMGidXdZwbf). The owner asked for all five first-pass proposals to
be drafted, saved the verdict "draft, Liberty County with Montgomery, all names" with the note "Look at compactness
of inner sub-metros" (draft 2 regroups them), then asked for the same check on East and North Harris and chose layout
C after a test of breaking the Kingwood district. Edits in `regions/pilot/out40/edits/a_houston.csv`
(`hou_review/to_edits.py`), checked and applied by `fix40.py` (287 edits, 0 errors, 0 new problems).

**What changed**
- **Eight sub-metros** (today five, 788k–2.16M): Inner Houston (Downtown, Third Ward & Sunnyside; Uptown, Bellaire &
  Sharpstown; 1.11M, compactness 0.56), West & Northwest Houston (Heights, Northside & Spring Branch; Northwest Harris;
  Alief & Westchase; 1.05M, 0.45), North & Northeast Harris (Greenspoint, Aldine & East Houston; Kingwood, Humble &
  Atascocita; 822k, 0.47), Cy-Fair, Katy, Klein, Tomball & Waller (1.25M), Montgomery & Liberty (932k), Fort Bend
  County (975k), East Harris & Bay Area (978k) and Galveston & Brazoria (788k). Houston's city limits are too
  irregular for a city-line split (Kingwood and Clear Lake are annexed far from the core).
- **Districts split:** Alief & Westchase apart from Uptown, Bellaire & Sharpstown (805k today); Kingwood, Humble &
  Atascocita apart from Greenspoint, Aldine & East Houston (736k today); Montgomery in two (The Woodlands, Magnolia &
  Willis; Conroe, East Montgomery & Liberty).
- **Liberty County** (Trump +60) leaves Galena Park and Cloverleaf for Conroe & East Montgomery; Crosby, Highlands &
  Barrett join the east Harris district (Baytown, Channelview & Galena Park).
- **Sub-districts:** Klein & Louetta split (Bammel & Lincoln Green to the Greenspoint district); Lake Houston to
  Atascocita; Huffman with Kingwood; Greenspoint (44k, under the floor) with Aldine.
- **Names:** 246 of 252 compass-style or qualified community names replaced by four naming agents (190 of all
  proposals flagged for a local check), plus 13 misplaced names fixed by hand, among them Downtown Houston (the main
  downtown sat in "Second Ward & Greater Eastwood (Northwest)"; the old "Downtown Houston" is the City Hall corner),
  Memorial Villages, Jersey Village & Addicks, Needville, Dayton, Downtown Richmond and Brazoria & Jones Creek.

**Install** (`install40.sh`: `prep40.py`, `release30.py` with `GEO_VERSION=3.9 PILOT_OUT=out40r`, release, units,
pops, `check_metros.py`, all ok). 601 tracts changed piece; frozen as pieces release 3.9. Result: 121 sub-metros,
636 districts (633 outside Puerto Rico), 2,171 sub-districts, 13,681 community areas, 3,587 atlas units (531 pieces).

**Downstream** as in 3.8, with the pillar move from 3.8 (`OLD_RELEASE=3.8 NEW_RELEASE=3.9`, old units in
`regions/pilot/base38/`).

Checks: job, pay and GDP sum checks failed 0 (3,509 units; QCEW rows 55,400 and 55,390); the pillar move re-cut 7 units with totals within 8e-9; indicator checks passed; all 33 app checks and all 72 page tests at 1440 and 390 px passed; Houston checked by eye at sub-metro and district level (eight sub-metros as layout C). Published as atlas v326–v331 (six parts, viewer code last).

## Geography release 3.10 (2026-12-21): the Washington review

Source: the metro-by-metro review of Washington (`regions/pilot/dc_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/G2zmakK2jLJSxifJ1itR1m). The owner asked for all six first-pass proposals to
be drafted and saved the verdict "draft, Frederick County with Montgomery, all names" with the note "Clarke County VA
to Loudoun Sub-Metro". Edits in `regions/pilot/out41/edits/a_washington.csv` (`dc_review/to_edits.py`), checked and
applied by `fix41.py` (210 edits, 0 errors, 0 new problems). Release numbers sort numerically (`release.py` vkey), so
3.10 follows 3.9.

**What changed**
- **District of Columbia in two districts** (one of 694k today): Washington: Northwest & Downtown (416k) and
  Washington: Capitol Hill & East of the River (277k). East of the River (Wards 7 and 8, 151k) is its own
  sub-district, apart from Capitol Hill & Near Northeast (income spread inside 0.50 today). NoMa & Truxton Circle
  (today "Shaw (East)", with Union Station) joins Capitol Hill & Near Northeast: without it the new district was 248k
  on activity (residents plus a third of jobs), under the 260k district floor.
- **Fairfax, Arlington & Alexandria in four districts:** Arlington & Alexandria (405k), Tysons, McLean, Reston &
  Herndon (368k), Annandale, Springfield & Mount Vernon (456k), and Fairfax City, Centreville & Burke (unchanged).
- **Prince William, Fauquier & Culpeper in two:** Woodbridge, Dale City & Manassas (435k; Buckhall and Woodbine join
  Manassas, linking it to Lake Ridge) and Gainesville, Fauquier & Culpeper (313k; Quantico stays with Gainesville).
- **Clarke County** (owner's note) joins Purcellville & Western Loudoun (now Purcellville, Western Loudoun & Clarke);
  the Loudoun sub-metro and district are Loudoun, Jefferson & Clarke (528k); the rest is Fauquier & Warren Counties.
- **Charles County:** Bensville and Bryans Road join Waldorf (Waldorf, Bensville & Bryans Road); La Plata & Southern
  Charles keeps the rest. Frederick County stays with Montgomery.
- **Names:** 184 of 193 compass-style or qualified community names replaced by two naming agents (91 of all proposals
  flagged for a local check), plus 3 misplaced names fixed by hand: Emmitsburg & Catoctin (was "Thurmont"), Woodsboro &
  Libertytown (was "Walkersville") and Trinidad & Ivy City (was "Ivy City & Brookland"; Brookland's core is next
  door). Some Stafford County names outside the briefs (Aquia Harbour, Sunnyside, Georgetown East) look misplaced and
  are left for a later pass.

**Install** (`install41.sh`: `prep41.py`, `release30.py` with `GEO_VERSION=3.10 PILOT_OUT=out41r`, release, units,
pops, `check_metros.py`, all ok). 299 tracts changed piece; frozen as pieces release 3.10. Result: 121 sub-metros,
639 districts (636 outside Puerto Rico), 2,172 sub-districts, 13,681 community areas, 3,589 atlas units (535 pieces).

**Downstream** as in 3.9, with the pillar move from 3.9 (`OLD_RELEASE=3.9 NEW_RELEASE=3.10`, old units in
`regions/pilot/base39/`).

Checks: job, pay and GDP sum checks failed 0 (3,511 units; QCEW rows 55,422 and 55,432); the pillar move re-cut 4 units with totals within 6e-8; indicator checks passed; all 33 app checks and all 72 page tests at 1440 and 390 px passed; Washington checked by eye at district level (15 districts). Published as atlas v332–v337 (six parts, viewer code last).

## Geography release 3.11 (2026-12-21): the Philadelphia review

Source: the metro-by-metro review of Philadelphia (`regions/pilot/phl_review/`: diagnostics, draft builder, naming
pass, review page https://claude.ai/artifact/WWSGEDzv3P1mubbC45zZnW). The owner asked for all six first-pass proposals
to be drafted, then: "Keep Philadelphia whole; merge Montgomery and Bucks", and saved the verdict "draft, all names".
Edits in `regions/pilot/out42/edits/a_philadelphia.csv` (`phl_review/to_edits.py`), checked and applied by
`fix42.py` (170 edits, 0 errors, 0 new problems).

**What changed**
- **Sub-metros along county lines** (today two of 2.08M and 2.16M): Philadelphia (1.57M), Montgomery & Bucks
  Counties (1.53M) and the new Delaware & Chester Counties (1.14M); South Jersey and Wilmington unchanged.
- **Montgomery:** Abington, Cheltenham & Lower Merion (368k) and Lansdale, Norristown & Pottstown (510k), in place of
  a district joining Lower Merion with Lansdale and Hatfield.
- **Philadelphia sub-districts split:** Lower North & River Wards into Kensington & River Wards and North Central &
  Brewerytown; South & Southwest into South Philadelphia and University City & Southwest; Mayfair & Oxford Circle
  (288k) into Frankford & Oxford Circle and Mayfair, Tacony & Rhawnhurst.
- **Delaware County sub-districts:** the inner boroughs as Upper Darby, Darby & Yeadon; Haverford and Springfield
  with Radnor, Marple & Media; Chester, Upland & Nether Providence apart from Upper Chichester and Village Green (now
  with Concord & Aston; vote spread 37.7 -> 25.6). Nether Providence joined Chester in the verdict build: without it
  the sub-district was 49.9k on activity, under the 50k floor. The county stays one district (a split left the inner
  half as mixed as the county).
- **Under the floor:** King of Prussia (42k) with Norristown & Plymouth; Upper Uwchlan & Coventry (43k) with
  Downingtown & Coatesville.
- **Names:** 125 of 151 compass-style or qualified community names replaced by three naming agents (76 of all
  proposals flagged for a local check), plus 6 misplaced fixed names corrected by hand: Newtown & Upper Makefield,
  Langhorne & Holland, Fox Chase & Burholme, Navy Yard & Stadiums, Newark (White Clay Creek) (the old "Pike Creek
  Valley", whose name moves to the area that holds the Pike Creek Valley CDP) and Chesapeake City & Cecilton (was
  "Hack Point"). Left for a later pass: South Jersey names with three places ("Audubon, Mount Ephraim & Oaklyn" and
  others) and the fixed "Overbrook".

**Install** (`install42.sh`: `prep42.py`, `release30.py` with `GEO_VERSION=3.11 PILOT_OUT=out42r`, release, units,
pops, `check_metros.py`, all ok). 219 tracts changed piece; frozen as pieces release 3.11. Result: 122 sub-metros,
639 districts (636 outside Puerto Rico), 2,173 sub-districts, 13,681 community areas, 3,589 atlas units (535 pieces).

**Downstream** as in 3.10, with the pillar move from 3.10 (`OLD_RELEASE=3.10 NEW_RELEASE=3.11`, old units in
`regions/pilot/base310/`).

Checks: job, pay and GDP sum checks failed 0 (3,511 units; QCEW rows 55,422 and 55,432); pillar totals unchanged (within 2e-16); indicator checks passed; all 33 app checks and all 72 page tests at 1440 and 390 px passed; Philadelphia checked by eye at sub-metro level (five sub-metros). Published as atlas v338–v343 (six parts, viewer code last).

## Geography release 3.59 (2027-01-02): the Tulsa review

Source: the metro-by-metro review of Tulsa, OK (`regions/pilot/tul_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/C5aaLAhQyJhj5gFLpSCnGr). Districts, sub-districts and names only (no sub-metros,
owner 2027-01-01). The owner asked for all three first-pass proposals to be drafted (six districts) and saved the verdict
"draft, all names" with the note "Keep Tulsa as a single district and consider recutting suburban into one fewer"; of
three suburban layouts tested, the owner chose "Okmulgee west". Edits in `regions/pilot/out90/edits/a_tulsa.csv`
(`tul_review/to_edits.py`), checked and applied by `fix90.py` (35 edits, 0 errors, no new problems; a note that the new
East Tulsa: Eastland & Longview sub-district has an island part: Stone Ridge meets the rest only at corner points, as it
did in today's East Tulsa sub-district).

**What changed**
- **Districts (4, was 3):** Tulsa, Sand Springs & Sapulpa (521k, vote spread 35.0) and Broken Arrow, Bixby & Okmulgee
  (318k) redrawn as Tulsa (409k, D+8, the city's four sub-districts), Sand Springs, Sapulpa, Jenks & Okmulgee (232k, with
  Bixby and Glenpool) and Broken Arrow, Coweta & Wagoner (198k); Owasso, Claremore & Skiatook (230k) unchanged.
- **Sub-districts (14, was 13):** East Tulsa (144k) into East Tulsa: Eastland & Longview (73k) and East Tulsa: Southroads
  & Briarglen (71k).
- **Names:** 29 community names replaced, of 31 briefed (one naming agent), 18 flagged for a local check. Broken Arrow's
  seven compass-named areas take district names (Rose District, Battle Creek, Vandever, Indian Springs, Forest Ridge, Aspen
  Creek & Cedar Ridge, Nienhuis Park); misleading names corrected (Gilcrease for "Far North Tulsa"; Porter & Fort Gibson
  Lake for "Wagoner (East)", which lies west of Wagoner; Oologah for "Sageeyah"); Owasso's central areas are Bailey Ranch
  and Redbud District. To check: "Sperry & Turley" leaves out Skiatook although 42% of its residents are in Skiatook city;
  the Catoosa place shares look inconsistent.

**Install** (`install90.sh`: `prep90.py`, `release30.py` with `GEO_VERSION=3.59 PILOT_OUT=out90r`, release, units, pops,
`check_metros.py`). 61 tracts changed piece; frozen as pieces release 3.59. Result: 188 sub-metros, 736 districts (729
outside Puerto Rico), 2,237 sub-districts, 13,681 community areas, 3,672 atlas units (3,594 outside Puerto Rico: 2,954
counties whole and 190 counties as 640 pieces).

**Downstream** as in 3.58 (`OLD_RELEASE=3.58 NEW_RELEASE=3.59`, old units in `regions/pilot/base358/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged; indicator checks passed; every geography change falls in the Tulsa metro (29 renamed, 4 community areas in a new sub-district; elsewhere only the previous release's name labels turn to "kept"); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v665-v671 (seven parts, the viewer code last), 2027-01-02.

## Geography release 3.58 (2027-01-02): the Tucson review

Source: the metro-by-metro review of Tucson, AZ (`regions/pilot/tus_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/BqHBHLxo77yNBgYYhLsQjh). Districts, sub-districts and names only (no sub-metros,
owner 2027-01-01). The owner asked for all three first-pass proposals to be drafted and saved the verdict "draft, all
names". Edits in `regions/pilot/out89/edits/a_tucson.csv` (`tus_review/to_edits.py`), checked and applied by `fix89.py` (57
edits, 0 errors; the two new flags are the Drexel Heights, Three Points & Ajo and Oro Valley & Catalina Foothills districts
under the 160k guide, as drafted).

**What changed**
- **Districts (6, was 3):** Tucson (590k), Oro Valley, Marana & Catalina Foothills (297k) and Sahuarita, Drexel Heights &
  Three Points (188k) redrawn as Tucson: Central, North & South Side (278k, D+46), East Tucson (220k, D+21; the least
  compact), Vail, Sahuarita & Green Valley (165k, R+5, with Civano and Rincon Valley), Drexel Heights, Three Points & Ajo
  (114k), Marana, Casas Adobes & Flowing Wells (171k) and Oro Valley & Catalina Foothills (126k, with Tanque Verde).
  (Marana with Oro Valley and Casas Adobes with the Foothills was tested; it left a district in two pieces.)
- **Sub-districts (14, was 12):** Tucson: East Side & Far East (155k) into Tucson: East Side (95k) and Tucson: Far East
  (60k); Tucson: South Side & Downtown (145k) into Tucson: Downtown & South Side (77k) and Tucson: Midvale Park & Sunnyside
  (68k, named after the naming pass). Both splits are long and thin on the city grid.
- **Names:** 46 community names replaced, of 48 briefed (one naming agent; one changed by hand: "Kolb Road (Voyager RV
  Resort)" named a business and became Kolb Road (Interstate 10)), 35 flagged for a local check. Strong matches to
  published boundaries (Amphi & Keeling, Sunnyside & Elvira, Garden District, University & West University); former CDPs
  for south-side pieces (Drexel-Alvernon, Littletown); Vail and Corona de Tucson now once each; outer areas take planned
  communities (Continental Ranch, Dove Mountain, Rancho Sahuarita, Quail Creek, Rancho Vistoso); the far east and
  southeast side names are the weakest.

**Install** (`install89.sh`: `prep89.py`, `release30.py` with `GEO_VERSION=3.58 PILOT_OUT=out89r`, release, units, pops,
`check_metros.py`). 270 tracts changed piece; frozen as pieces release 3.58. Result: 188 sub-metros, 735 districts (728
outside Puerto Rico), 2,236 sub-districts, 13,681 community areas, 3,671 atlas units (3,593 outside Puerto Rico: 2,954
counties whole and 190 counties as 639 pieces).

**Downstream** as in 3.57 (`OLD_RELEASE=3.57 NEW_RELEASE=3.58`, old units in `regions/pilot/base357/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged; indicator checks passed; every geography change falls in the Tucson metro (46 renamed, 6 community areas in new sub-districts; elsewhere only the previous release's name labels turn to "kept"); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v658-v664 (seven parts, the viewer code last), 2027-01-02.

## Geography release 3.57 (2027-01-02): the Buffalo review

Source: the metro-by-metro review of Buffalo-Cheektowaga, NY (`regions/pilot/buf_review/`: diagnostics, draft builder,
naming pass, review page https://claude.ai/artifact/QTGhzbQx9yXd54CZFPJb7W). Districts, sub-districts and names only (no
sub-metros, owner 2027-01-01). The owner asked for all three first-pass proposals to be drafted and saved the verdict
"draft, all names". Edits in `regions/pilot/out88/edits/a_buffalo.csv` (`buf_review/to_edits.py`), checked and applied by
`fix88.py` (45 edits, 0 errors, no new flags).

**What changed**
- **Districts (5, was 3):** Amherst, Cheektowaga & Southtowns (565k) and Buffalo, Kenmore & Tonawanda (382k) redrawn as
  Buffalo (275k, D+52, the city; vote spread 23.4, East Side against South Buffalo), Amherst, Tonawanda & Grand Island
  (233k, D+16, with Kenmore), Cheektowaga, Lancaster & Clarence (189k, with Depew and Alden) and Southtowns (249k: West
  Seneca, Lackawanna, Hamburg, Orchard Park, East Aurora, Evans, Springville); Niagara County (209k) unchanged. (Splitting
  the Southtowns left a rural district of 94k and was not drafted.)
- **Sub-districts (14, was 13):** Buffalo: East Side & South Buffalo (155k) into Buffalo: East Side (80k, D+76) and
  Buffalo: Downtown & South Buffalo (76k; named after the naming pass found Downtown and Larkinville in it). (Splitting
  Amherst was tested; one half came out long and thin.)
- **Names:** 38 community names replaced, of 44 (43 briefed to one naming agent, plus Grand Island by hand: "Grand Island
  & Grandyle Village" is all Grand Island town, Grandyle Village lying in the Tonawanda area), 23 flagged for a local
  check. Checked against Open Data Buffalo planning-neighbourhood tags, two names pointed at the wrong neighbourhoods
  (now Hamlin Park & Fillmore-Leroy; Downtown & Larkinville); repeated place names mostly weren't real (Town of Lancaster,
  Angola & Derby, Lewiston); Williamsville is split three ways (landmark qualifiers, low confidence); the Niagara Falls and
  Town of Tonawanda names are the least certain.

**Install** (`install88.sh`: `prep88.py`, `release30.py` with `GEO_VERSION=3.57 PILOT_OUT=out88r`, release, units, pops,
`check_metros.py`). 261 tracts changed piece; frozen as pieces release 3.57. Result: 188 sub-metros, 732 districts (725
outside Puerto Rico), 2,234 sub-districts, 13,681 community areas, 3,668 atlas units (3,590 outside Puerto Rico: 2,954
counties whole and 190 counties as 636 pieces).

**Downstream** as in 3.56 (`OLD_RELEASE=3.56 NEW_RELEASE=3.57`, old units in `regions/pilot/base356/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged; indicator checks passed; every geography change falls in the Buffalo metro (38 renamed, 7 community areas in a new sub-district; elsewhere only the previous release's name labels turn to "kept"); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v651-v657 (seven parts, the viewer code last), 2027-01-02.

## Geography release 3.56 (2027-01-02): the Hartford review

Source: the metro-by-metro review of Hartford-West Hartford-East Hartford, CT (`regions/pilot/hfd_review/`: diagnostics,
draft builder, naming pass, review page https://claude.ai/artifact/CjvrwXaeJhK1cD4XeyvCbS). Districts, sub-districts and
names only (no sub-metros, owner 2027-01-01). Connecticut counts 2024 votes by town, so areas within one town share a
margin. The owner asked for all four first-pass proposals to be drafted and saved the verdict "draft, all names". Edits in
`regions/pilot/out87/edits/a_hartford.csv` (`hfd_review/to_edits.py`), checked and applied by `fix87.py` (45 edits, 0
errors; the one new flag is the Vernon, Tolland & Storrs district under the 160k guide, as drafted, and a note on an
empty island tract, repaired by the installer).

**What changed**
- **Districts (6, was 4):** Hartford, New Britain & Manchester (510k, vote spread 23.9) and West Hartford, Farmington
  Valley & Enfield (299k) redrawn as Hartford, West Hartford & Windsor (239k, D+59, with Bloomfield), New Britain,
  Wethersfield & Southington (239k, D+9), East Hartford, Manchester & Glastonbury (176k, with South Windsor) and Farmington
  Valley & Enfield (182k, the least compact, wrapping round Windsor); Vernon, Tolland & Storrs (158k) loses South Windsor;
  Lower Connecticut River Valley (177k) unchanged. (Hartford with East Hartford across the river was tested; it left two
  districts in two pieces.)
- **Sub-districts (18, was 16):** the Hartford city sub-district (122k) into Hartford: North End & Downtown (56k) and
  Hartford: South End & Frog Hollow (65k); South Windsor to Manchester & South Windsor (88k), leaving Vernon, Tolland &
  Ellington (90k); Lower Connecticut River & Shoreline (105k) into Clinton, Old Saybrook & Old Lyme (63k) and Haddam, East
  Hampton & Durham (42k).
- **Names:** 29 community names replaced, of 36 briefed (one naming agent), 18 flagged for a local check. Whole-town areas
  take the town's plain name (Avon, Bloomfield, Manchester); the crossed Granby and Simsbury names corrected (Granby & East
  Granby, Simsbury & North Granby, Weatogue); West Hartford's parts take Bishops Corner, Elmwood and Corbins Corner (the
  Center is split between two); New Britain's five parts all flagged; the airport pieces are Bradley International Airport
  and Bradley Air National Guard Base.

**Install** (`install87.sh`: `prep87.py`, `release30.py` with `GEO_VERSION=3.56 PILOT_OUT=out87r`, release, units, pops,
`check_metros.py`). 249 tracts changed piece; frozen as pieces release 3.56. Result: 188 sub-metros, 730 districts (723
outside Puerto Rico), 2,233 sub-districts, 13,681 community areas, 3,666 atlas units (3,588 outside Puerto Rico: 2,954
counties whole and 190 counties as 634 pieces).

**Downstream** as in 3.55 (`OLD_RELEASE=3.55 NEW_RELEASE=3.56`, old units in `regions/pilot/base355/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (5 re-cut units); indicator checks passed; every geography change falls in the Hartford metro (29 renamed, 9 community areas in new sub-districts; elsewhere only the previous release's name labels turn to "kept"); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v644-v650 (seven parts, the viewer code last), 2027-01-02.

## Geography release 3.55 (2027-01-01): the Grand Rapids review

Source: the metro-by-metro review of Grand Rapids-Wyoming-Kentwood, MI (`regions/pilot/grr_review/`: diagnostics, draft
builder, naming pass, review page https://claude.ai/artifact/WAPhE8pwoZuC9qnWcs9wTk). Districts, sub-districts and names
only (no sub-metros, owner 2027-01-01). The owner asked for all four first-pass proposals to be drafted and saved the
verdict "draft, all names". Edits in `regions/pilot/out86/edits/a_grandrapids.csv` (`grr_review/to_edits.py`), checked and
applied by `fix86.py` (40 edits, 0 errors; the two new flags are the Lakeshore and East Ottawa districts under the 160k
guide, as drafted).

**What changed**
- **Districts (6, was 3):** Grand Rapids, Wyoming & Kentwood (449k), Outer Kent, Ionia & Montcalm (401k, with Barry County
  unnamed) and Ottawa County (334k) redrawn as Grand Rapids (199k, D+42, the city), South Kent (244k: Wyoming, Grandville,
  Kentwood, Cutlerville, Byron, Gaines, Caledonia, Cascade), North & East Kent (233k: Plainfield, Rockford, Cannon, Sparta,
  Comstock Park, Walker, Forest Hills, East Grand Rapids), Barry, Ionia & Montcalm (200k, R+36), Lakeshore (159k: Holland,
  Park, Grand Haven, Spring Lake) and East Ottawa (149k, R+35: Allendale, Georgetown, Jenison, Hudsonville, Coopersville).
- **Sub-districts (16, was 14):** the Grand Rapids city sub-district (199k) into Grand Rapids: North End & West Side (102k)
  and Grand Rapids: South & East Side (96k); Walker (Kent County) out of the long Walker, Grand Haven & Spring Lake
  sub-district into Walker, Comstock Park & Sparta (80k); Allendale & Northeast Ottawa (58k, new, with Coopersville and
  Tallmadge); Grand Haven & Spring Lake (63k); Georgetown, Jenison & Hudsonville (91k).
- **Names:** 26 community names replaced, of 32 briefed (one naming agent), 17 flagged for a local check. Several rural
  names pointed at the wrong places and now name the towns they hold (Stanton & Sheridan, Lakeview & Six Lakes, Edmore &
  Crystal, Carson City, Delton & Prairieville); organisation names replaced (Millbrook & Ridgemoor; Southeast Community &
  Black Hills); Wyoming's and Kentwood's compass parts take local area, school-district and street names (Godfrey-Lee &
  Wyoming Park, Rogers Heights & Godwin Heights, Burlingame Heights, Kentwood (Kelloggsville)). Open: Portland city is split
  about in half between two Ionia areas (Portland & Lyons; Lake Odessa & Danby Township).

**Install** (`install86.sh`: `prep86.py`, `release30.py` with `GEO_VERSION=3.55 PILOT_OUT=out86r`, release, units, pops,
`check_metros.py`). 210 tracts changed piece; frozen as pieces release 3.55. Result: 188 sub-metros, 728 districts (721
outside Puerto Rico), 2,231 sub-districts, 13,681 community areas, 3,664 atlas units (3,586 outside Puerto Rico: 2,954
counties whole and 190 counties as 632 pieces).

**Downstream** as in 3.54 (`OLD_RELEASE=3.54 NEW_RELEASE=3.55`, old units in `regions/pilot/base354/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (5 re-cut units); indicator checks passed; every geography change falls in the Grand Rapids metro (26 renamed, 10 community areas in new sub-districts; elsewhere only the previous release's name labels turn to "kept"); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v637-v643 (seven parts, the viewer code last), 2027-01-02.

## Geography release 3.54 (2027-01-01): the Birmingham review

Source: the metro-by-metro review of Birmingham, AL (`regions/pilot/bhm_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/YXiCmVm1jTqRJkshjQH9Pc). Districts, sub-districts and names only (no sub-metros,
owner 2027-01-01; Birmingham had been named for sub-metros and was dropped before its review). The owner asked for all four
first-pass proposals to be drafted and saved the verdict "draft, all names". Edits in
`regions/pilot/out85/edits/a_birmingham.csv` (`bhm_review/to_edits.py`), checked and applied by `fix85.py` (48 edits, 0
errors; the one new flag is the Calera, Columbiana, Chilton & Bibb district under the 160k guide, as drafted).

**What changed**
- **Districts (6, was 3):** Birmingham, Hoover & Bessemer (462k, in three pieces, vote spread 47.5) regrouped into
  Birmingham & Bessemer (238k, D+67, 26.0) and Over the Mountain & Hoover (177k, 17.8), with Hueytown & Pleasant Grove to the
  north side; North Jefferson, St. Clair & Walker (427k) into Trussville, Gardendale & Hueytown (250k, 41.2) and Walker,
  Blount & St. Clair (224k, R+71, 10.3); Shelby, Chilton & Bibb (309k) into North Shelby (170k) and Calera, Columbiana,
  Chilton & Bibb (139k).
- **Sub-districts (15, was 14):** the Birmingham city sub-district (178k) into Birmingham: East Lake & North Birmingham
  (89k) and Birmingham: Ensley, West End & Southside (89k). (Splitting Trussville, Center Point & Irondale was tested; both
  halves came out in two pieces.)
- **Names:** 38 community names replaced, of 38 briefed (one naming agent, plus Meadowbrook by hand: "Meadowbrook & Eagle
  Point" holds none of Eagle Point), 18 flagged for a local check: places split in name but whole in fact take the plain
  city name (Center Point, Vestavia Hills, Jasper, Pelham, Alabaster, Helena, Chelsea, Clanton, Oneonta); areas named for
  places they don't contain renamed; Hoover's areas take local names (Bluff Park, Ross Bridge, Riverchase, Greystone);
  Birmingham areas take the city's community names.

**Install** (`install85.sh`: `prep85.py`, `release30.py` with `GEO_VERSION=3.54 PILOT_OUT=out85r`, release, units, pops,
`check_metros.py`). 244 tracts changed piece; frozen as pieces release 3.54. Result: 188 sub-metros, 725 districts (718
outside Puerto Rico), 2,229 sub-districts, 13,681 community areas, 3,663 atlas units (3,585 outside Puerto Rico: 2,955
counties whole and 189 counties as 630 pieces).

**Downstream** as in 3.53 (`OLD_RELEASE=3.53 NEW_RELEASE=3.54`, old units in `regions/pilot/base353/`). The container
restarted during the second downstream step; its half-written outputs were reset to the last commit and the step re-run in
full.

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (5 re-cut units); indicator checks passed; every change falls in the Birmingham metro (38 renamed, 4 community areas in a new sub-district); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v630-v636 (seven parts, the viewer code last), 2027-01-01.

## Geography release 3.53 (2027-01-01): the Fresno review

Source: the metro-by-metro review of Fresno, CA (`regions/pilot/fat_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/XPTqNGMczMRx9ak3f3j9Yv). Districts, sub-districts and names only (no sub-metros,
owner 2027-01-01). The owner asked for all four first-pass proposals to be drafted and saved the verdict "draft, all names".
Edits in `regions/pilot/out84/edits/a_fresno.csv` (`fat_review/to_edits.py`), checked and applied by `fix84.py` (61 edits, 0
errors, 0 new problems).

**What changed**
- **Districts (6, was 4):** Southeast Fresno, Clovis & Sanger (467k, vote spread 23.7) in two: Clovis, Sanger & Reedley
  (237k, R+19, 15.6) and Southeast Fresno (230k, D+18, 14.0). Central & North Fresno (369k) in two: North Fresno (204k) and
  Downtown & West Fresno (175k), which takes the southwest Fresno area (10k) from the Kerman district (now 190k).
- **Sub-districts (13, was 11):** Roosevelt & McLane (170k) into Fresno: McLane & Sunnyside (82k) and Fresno: Roosevelt &
  Downtown East (88k); Downtown, Fresno High & West (165k) into West Fresno: Pratton & Bullard (70k) and Fresno: Fresno High,
  Roeding & Downtown (105k, with the southwest Fresno area).
- **Names:** 52 community names replaced, of 52 briefed (one naming agent, plus the Fowler swap by hand), 44 flagged for a
  local check (fresno.gov and Wikipedia were blocked): the existing "Fowler" area holds Malaga, Easton and Washington Colony
  (now Malaga & Easton) and Fowler city's area becomes Fowler; "Pratton", "Melvin" and "Storey" replaced (West Area, Old
  Town Clovis, Parksdale & Madera Ranchos); misplaced labels fixed (Fresno State & El Dorado Park, Pinedale & River Park,
  Highway City); garbled multi-compass names replaced, many by planning-area labels with a school, park or street in brackets.

**Install** (`install84.sh`: `prep84.py`, `release30.py` with `GEO_VERSION=3.53 PILOT_OUT=out84r`, release, units, pops,
`check_metros.py`). 184 tracts changed piece; frozen as pieces release 3.53. Result: 188 sub-metros, 722 districts (715
outside Puerto Rico), 2,228 sub-districts, 13,681 community areas, 3,661 atlas units (3,583 outside Puerto Rico: 2,956
counties whole and 188 counties as 627 pieces).

**Downstream** as in 3.52 (`OLD_RELEASE=3.52 NEW_RELEASE=3.53`, old units in `regions/pilot/base352/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (5 re-cut units); indicator checks passed; every change falls in the Fresno metro (52 renamed, 10 community areas in new or regrouped sub-districts); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v623-v629 (seven parts, the viewer code last), 2027-01-01.

## Geography release 3.52 (2027-01-01): the Salt Lake City review

Source: the metro-by-metro review of Salt Lake City-Murray, UT (`regions/pilot/slc_review/`: diagnostics, draft builder,
naming pass, review page https://claude.ai/artifact/QESQmhpJCsqxavxE9TiD7s). Districts, sub-districts and names only (no
sub-metros, owner 2027-01-01). The owner asked for all four first-pass proposals to be drafted and saved the verdict "draft,
all names". Edits in `regions/pilot/out83/edits/a_saltlakecity.csv` (`slc_review/to_edits.py`), checked and applied by
`fix83.py` (72 edits, 0 errors, 0 new problems).

**What changed**
- **Districts (6, was 4):** West Valley, West Jordan & Tooele (480k) in two: West Valley, Kearns & Taylorsville (234k, vote
  spread 6.4) and West Jordan, Magna & Tooele (246k, 17.3). Salt Lake City, Millcreek & Murray (395k) in two: Salt Lake City
  (212k) and Millcreek, Murray & Holladay (183k, with South Salt Lake).
- **Sub-districts (16, was 13; 54k-112k, was 37k-178k):** West Valley City & Kearns into West Valley City (94k) and Kearns &
  West Valley City (West) (84k); West Jordan & Magna into West Jordan (91k, with the South Valley airport) and Magna &
  Oquirrh (67k); Herriman, Riverton & Bluffdale into Herriman (77k) and Riverton & Bluffdale (54k); Sandy & Cottonwood
  Heights, Draper and Midvale regrouped into Midvale & North Sandy (65k), Sandy & Draper (72k) and Cottonwood Heights & East
  Sandy (79k).
- **Names:** 55 community names replaced, of 59 briefed (one naming agent), 43 flagged for a local check (the split
  west-side suburbs were placed from search summaries and coordinates): wrong names fixed (East Central & University, East
  Liberty Park, Midvale, Grantsville); the downtown split runs east-west (Capitol Hill & Gateway; Downtown & Ballpark); West
  Valley City takes its old community names (Granger, Hunter, Redwood & Chesterfield); "East Millcreek, East Bench &
  Yalecrest" is East Millcreek & Olympus Cove (its shape also takes in the Salt Lake City foothills; a re-cut is left for
  later).

**Install** (`install83.sh`: `prep83.py`, `release30.py` with `GEO_VERSION=3.52 PILOT_OUT=out83r`, release, units, pops,
`check_metros.py`). 173 tracts changed piece; frozen as pieces release 3.52. Result: 188 sub-metros, 720 districts (713
outside Puerto Rico), 2,226 sub-districts, 13,681 community areas, 3,659 atlas units (3,581 outside Puerto Rico: 2,956
counties whole and 188 counties as 625 pieces).

**Downstream** as in 3.51 (`OLD_RELEASE=3.51 NEW_RELEASE=3.52`, old units in `regions/pilot/base351/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (4 re-cut units); indicator checks passed; every change falls in the Salt Lake City metro (55 renamed, 14 community areas in new or regrouped sub-districts); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v616-v622 (seven parts, the viewer code last), 2027-01-01.

## Geography release 3.51 (2027-01-01): the Richmond review

Source: the metro-by-metro review of Richmond, VA (`regions/pilot/ric_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/SXa67mfQ4FLEVm3TWWZWe7). Districts, sub-districts and names only (no sub-metros, owner
2027-01-01). The owner asked for all four first-pass proposals to be drafted and saved the verdict "draft, all names". Edits
in `regions/pilot/out82/edits/a_richmond.csv` (`ric_review/to_edits.py`), checked and applied by `fix82.py` (51 edits, 0
errors; the two new flags are the two districts under the 160k guide, as drafted).

**What changed**
- **Districts (7, was 3):** Chesterfield & Tri-Cities (563k) in three: Tri-Cities (210k), North Chesterfield (198k) and
  Southwest Chesterfield (155k). Richmond, Eastern Henrico & Mechanicsville (420k, vote spread 45.6) and Western Henrico,
  Hanover & Goochland (406k, 30.2) regrouped into four: City of Richmond (237k, 14.8), Eastern & Northern Henrico (134k,
  18.5), Western Henrico (209k, 7.7) and Hanover, New Kent, Goochland & Powhatan (246k, 11.4).
- **Sub-districts (18, was 17):** Brandermill, Swift Creek & Ettrick (155k) into Brandermill, Otterdale & Swift Creek (79k)
  and Afton, Greenbriar & Ettrick (77k).
- **Names:** 42 community names replaced, of 43 briefed (one naming agent, plus Fort Lee and Fort Pickett added by hand as
  Fort Gregg-Adams and Fort Barfoot), 14 flagged for a local check: "Far West" (a planning district) is Near West End;
  crossroads placeholders replaced (Burgess, Otterdale, Carps Corner, Plain View, Lanes Corner); whole-county areas take the
  county or county seat (King William & West Point, Charles City, Amelia Court House); the Mechanicsville parts are Cold
  Harbor and Rural Point.

**Install** (`install82.sh`: `prep82.py`, `release30.py` with `GEO_VERSION=3.51 PILOT_OUT=out82r`, release, units, pops,
`check_metros.py`). 185 tracts changed piece; frozen as pieces release 3.51. Result: 188 sub-metros, 718 districts (711
outside Puerto Rico), 2,223 sub-districts, 13,681 community areas, 3,657 atlas units (3,579 outside Puerto Rico: 2,956
counties whole and 188 counties as 623 pieces).

**Downstream** as in 3.50 (`OLD_RELEASE=3.50 NEW_RELEASE=3.51`, old units in `regions/pilot/base350/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (6 re-cut units); indicator checks passed; every change falls in the Richmond metro (42 renamed, 3 community areas in a new sub-district); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v609-v615 (seven parts, the viewer code last), 2027-01-01.

## Geography release 3.50 (2027-01-01): the Louisville review

Source: the metro-by-metro review of Louisville/Jefferson County, KY-IN (`regions/pilot/lou_review/`: diagnostics, draft
builder, naming pass, review page https://claude.ai/artifact/FiWN6fhArrTtEsbUtLoycA). The first review after the owner
skipped sub-metros for the remaining metros (districts, sub-districts and names only). The owner asked for all four
first-pass proposals to be drafted and saved the verdict "draft, all names". Edits in
`regions/pilot/out81/edits/a_louisville.csv` (`lou_review/to_edits.py`), checked and applied by `fix81.py` (68 edits, 0
errors; the one new flag is the outer Indiana district under the 160k guide, as drafted).

**What changed**
- **Sub-metros:** none, as before.
- **Districts (8, was 6):** South End, Okolona & Jeffersontown (373k) in two: South End & Shively (176k) and
  Jeffersontown, Okolona & Fern Creek (197k). Southern Indiana (312k, which held Meade County, Kentucky, joined only across
  the Ohio) in two: New Albany & Jeffersonville (164k, R+8) and Corydon, Salem, Charlestown & Meade County (148k, R+49, a
  little under the 160k guide).
- **Sub-districts (18, was 16):** the South End (176k) into Louisville: Shively & Iroquois Park (59k) and Pleasure Ridge
  Park & Valley Station (117k; an even north-south split leaves two Iroquois Park areas cut off); Jeffersontown, Okolona &
  Fern Creek (197k) into Jeffersontown & Buechel (106k) and Okolona & Fern Creek (91k).
- **Names:** 59 community names replaced, of 61 briefed (one naming agent; the two Fort Knox areas kept), 30 flagged for a
  local check: Louisville Metro planning-district labels replaced by neighbourhoods (South-Central Dixie -> Pleasure Ridge
  Park and Valley Station; Northwest Core -> Shawnee & Portland; Southeast Core (Northeast) -> Highlands); the "Iroquois
  Park" areas mostly surround the park (Beechmont & Iroquois Park, Iroquois & Kenwood Hill, Auburndale, Parkwood); crossroads
  placeholders replaced (Buck Grove, Mott Station, Galena, Nazareth, Hooper); split cities qualified in parentheses.

**Install** (`install81.sh`: `prep81.py`, `release30.py` with `GEO_VERSION=3.50 PILOT_OUT=out81r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 119 tracts changed piece; frozen as pieces release 3.50. Result: 188
sub-metros, 714 districts (707 outside Puerto Rico), 2,222 sub-districts, 13,681 community areas, 3,656 atlas units
(3,578 outside Puerto Rico: 2,956 counties whole and 188 counties as 622 pieces).

**Downstream** as in 3.49 (`OLD_RELEASE=3.49 NEW_RELEASE=3.50`, old units in `regions/pilot/base349/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (4 re-cut units); indicator checks passed; every change falls in the Louisville metro (59 renamed, 10 community areas in new sub-districts); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v602-v608 (seven parts, the viewer code last), 2027-01-01.

## Geography release 3.49 (2027-01-01): the Little Rock review (names only)

Source: the metro-by-metro review of Little Rock-North Little Rock-Conway, AR (`regions/pilot/lrk_review/`: diagnostics,
draft builder, naming pass, review page https://claude.ai/artifact/L1RVQZMqQfAHNLypqyptnx). Little Rock was one of four
named metros under 1.5M given sub-metros. The draft had two sub-metros (Little Rock & Pulaski County 405k; Saline,
Faulkner & Lonoke 373k), Landmark to the Little Rock district, Little Rock's downtown and south sub-district in two and
the north shore regrouped. The owner saved "keep today, all names" and, asked, confirmed it: Little Rock keeps today's
boundaries and no sub-metros, and leaves `MID_NAMED` in `regions/metros/check_metros.py` (spec note in
`docs/specs/subregions-districts.md`). Edits in `regions/pilot/out80/edits/a_littlerock.csv` (`lrk_review/to_edits.py`,
names only), checked and applied by `fix80.py` (23 edits, 0 errors, 0 new problems).

**What changed**
- **Names only:** 23 community names replaced, of 23 briefed (one naming agent), 15 flagged for a local check. The
  "Downtown Little Rock (West/East)" areas are John Barrow & Boyle Park and Central High & Oak Forest, and the real downtown,
  in "Central Little Rock", is Downtown & Hillcrest; obscure map points replaced (Pebble Beach Park, Douglas Corner, Rusty
  Pines); the rural area called just "Little Rock" is Roland & Ferndale, Far West Little Rock is Chenal Valley & Pinnacle;
  "North Little Rock (East)", mostly on the north bank, is McAlmont & Galloway; "Jacksonville (South)", the whole city, is
  Jacksonville; downtown Benton is Benton (Downtown).
- Sub-metros, districts, sub-districts and community-area boundaries unchanged.

**Install** (`install80.sh`: `prep80.py`, `release30.py` with `GEO_VERSION=3.49 PILOT_OUT=out80r`, release, units, pops,
`check_metros.py`). 0 tracts changed piece; frozen as pieces release 3.49. Result as in 3.48: 188 sub-metros, 712
districts (705 outside Puerto Rico), 2,220 sub-districts, 13,681 community areas, 3,654 atlas units.

**Downstream** as in 3.48 (`OLD_RELEASE=3.48 NEW_RELEASE=3.49`, old units in `regions/pilot/base348/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (0 re-cut units); indicator checks passed; every name change falls in the Little Rock metro (23 renamed, no boundary changed); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v598-v601 (four parts, the viewer code last), 2027-01-01.

## Geography release 3.48 (2027-01-01): the Memphis review

Source: the metro-by-metro review of Memphis, TN-MS-AR (`regions/pilot/mem_review/`: diagnostics, draft builder, naming
pass, review page https://claude.ai/artifact/K7RpGSr5HFPi5KdbQBSgdG). Memphis is one of four covered metros under 1.5M
given sub-metros (owner, 2027-01-01; `docs/specs/subregions-districts.md`, "Metros under 1.5M"). The owner asked for all
four first-pass proposals to be drafted, asked for better district compactness and chose option B of an exhaustive search,
then saved the verdict "draft, all names". Edits in `regions/pilot/out79/edits/a_memphis.csv` (`mem_review/to_edits.py`),
checked and applied by `fix79.py` (64 edits, 0 errors, 0 new problems).

**What changed**
- **Sub-metros (2, was none):** by the state line. Memphis & West Tennessee (1.06M, with West Memphis, Arkansas, which
  faces the city across the river bridges) and North Mississippi (278k, one district), a named state-line exception under
  the 350k floor (`SM_EXCEPT` and `MID_NAMED` in `regions/metros/check_metros.py`).
- **Districts (5, was 3):** Marshall & Benton Counties join the Mississippi district, now DeSoto, Tate, Tunica, Marshall &
  Benton. The Tennessee side in four (option B): Downtown, Whitehaven, Frayser & West Memphis; East Memphis, University &
  Hickory Hill; Cordova, Germantown, Collierville & Lakeland; Bartlett, Millington, Tipton & Fayette. District
  compactness 0.28 to 0.32, vote spread 27.0 to 25.6. Sub-districts unchanged.
- **Names:** 53 community names replaced, of 55 briefed (one naming agent): single-town areas drop compass labels
  (Millington, Oakland, Marion, Hernando); split areas take landmarks (Whitehaven (Graceland), Collierville (Town Square));
  official parts become recognised neighbourhoods (Midtown; Downtown & Medical District; Berclair; Soulsville); 38
  flagged for a local check.

**Install** (`install79.sh`: `prep79.py`, `release30.py` with `GEO_VERSION=3.48 PILOT_OUT=out79r`, release, units, pops,
`check_metros.py`; San Juan's five districts from 3.47 kept). 249 tracts changed piece; frozen as pieces release 3.48.
Result: 188 sub-metros, 712 districts (705 outside Puerto Rico), 2,220 sub-districts, 13,681 community areas, 3,654
atlas units (3,576 outside Puerto Rico: 2,957 counties whole and 187 counties as 619 pieces).

**Downstream** as in 3.47 (`OLD_RELEASE=3.47 NEW_RELEASE=3.48`, old units in `regions/pilot/base347/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (4 re-cut units); indicator checks passed; every change falls in the Memphis metro (no community area changed parent; 53 renamed); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v591-v597 (seven parts, the viewer code last), 2027-01-01.

## Geography release 3.47 (2026-12-31): the San Juan review

Source: the review of San Juan-Bayamón-Caguas, PR (`regions/pilot/sju_review/`: district diagnostics, draft builder,
review page https://claude.ai/artifact/6M4jAziu1vdc9bPtgFKsTy). Puerto Rico has no sub-districts or community areas (job
data, vote data and the pillars do not cover it), so the owner chose to review districts and names only. The owner asked
for the proposal to be drafted; the review page's verdict did not reach its store, so the owner gave it in the session:
"Draft, draft names".

**What changed**
- **Districts (5, was 3), whole municipios:** San Juan, Guaynabo & Cataño (440k, 82% of resident workers work inside);
  Carolina & the Northeast (`41980-D04`, 382k: Carolina, Trujillo Alto, Loíza, Canóvanas, Río Grande, Luquillo, Fajardo,
  Ceiba); Bayamón & the Toas (383k: Bayamón, Toa Baja, Toa Alta, Dorado, Naranjito); North Coast & Central Mountains
  (`41980-D05`, 309k: Vega Baja to Orocovis and Ciales, 11 municipios); Caguas, Cayey & Humacao (510k, plus Aguas Buenas),
  in place of San Juan, Carolina & the Northeast (917k, compactness 0.13), Bayamón, North Coast & Central Mountains (620k)
  and Caguas, Cayey & Humacao (487k). No sub-metros.

**New step** (`regions/pilot/pr_districts.py`): Puerto Rico's districts are groups of whole municipios built by
`metros/build_metros.py` and left unchanged by `release30.py`, so the tract-level edits (`fixNN.py`) cannot change them.
The step rewrites one Puerto Rico area's rows in `crosswalk_unit_metro.csv`, `districts.csv` (work inside from the ACS
2016-2020 county-to-county flows, as `build_metros.py` computes it), `districts.geojson`, `metro_units.geojson`,
`metro_registry.csv` and `metro_names.csv` from the reviewed groups.

**Install** (`install78.sh`: no tract edits, the other metros reinstall from `out77r`; `release30.py` with
`GEO_VERSION=3.47`, its names pass, `pr_districts.py`, release, units, pops, `check_metros.py`). 0 tracts changed piece;
frozen as pieces release 3.47. Result: 186 sub-metros, 710 districts (703 outside Puerto Rico), 2,220 sub-districts,
13,681 community areas, 3,652 atlas units. The atlas text "districts outside Puerto Rico" had counted the two districts of
Puerto Rico outside San Juan as outside Puerto Rico (705 in 3.46 should have read 703); it now reads 703.

**Downstream** as in 3.46 (`OLD_RELEASE=3.46 NEW_RELEASE=3.47`, old units in `regions/pilot/base346/`).

Checks: job, pay and GDP sum checks failed 0; no atlas unit re-cut; indicator checks passed; only San Juan's 21 municipios changed district, no community area changed; all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v588-v590 (three parts, the viewer code last), 2026-12-31.

## Geography release 3.46 (2026-12-31): the Raleigh review

Source: the metro-by-metro review of Raleigh-Cary, NC (`regions/pilot/rdu_review/`: diagnostics, draft builder, naming
pass, review page https://claude.ai/artifact/FvrUvDMKiR29zF2YfDNYFH). The owner asked for both first-pass proposals to
be drafted and saved the verdict "draft, all names". Edits in `regions/pilot/out77/edits/a_raleigh.csv`
(`rdu_review/to_edits.py`), checked and applied by `fix77.py` (59 edits, 0 errors, 0 new problems).

**What changed**
- **Sub-metros:** none, as before: Wake County holds 79% (the mid-size rule's single-county case).
- **Districts (6, was 5):** the Raleigh district (509k, vote spread 16.0) in two: Raleigh: North & Northwest (261k, 8.9)
  and Raleigh: Downtown, South & Garner (300k, 16.9: West Raleigh & Mordecai, the Southeast, South & East, and Garner);
  Apex, Holly Springs & Fuquay-Varina comes to 267k without Garner. Sub-districts unchanged (the Smithfield, Selma,
  Benson & Willow Spring sub-district was tested in two splits; neither lowered its vote spread).
- **Names:** 57 community names replaced, of 59 briefed (one naming agent): names that pointed elsewhere corrected (the
  Buffaloe Road area, not Winter Park; Youngsville, the Falls Lake side and Bunn for the Franklin County "Mays
  Crossroads" areas; Auburn; Hopkins & Riley Hill); western Johnston takes McGee's Crossroads, Willow Spring and the
  Cleveland community; Archer Lodge and Flowers Plantation; 49 flagged for a local check.

**Install** (`install77.sh`: `prep77.py`, `release30.py` with `GEO_VERSION=3.46 PILOT_OUT=out77r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 152 tracts changed piece; frozen as pieces release 3.46. Result: 186
sub-metros, 708 districts (705 outside Puerto Rico), 2,220 sub-districts, 13,681 community areas, 3,652 atlas units
(3,574 outside Puerto Rico: 2,957 counties whole and 187 counties as 617 pieces).

**Downstream** as in 3.45 (`OLD_RELEASE=3.45 NEW_RELEASE=3.46`, old units in `regions/pilot/base345/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (3 re-cut units); indicator checks passed; every change falls in the Raleigh metro (no community area changed parent; 57 renamed); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v581-v587 (seven parts, the viewer code last), 2026-12-31.

## Geography release 3.45 (2026-12-31): the Oklahoma City review

Source: the metro-by-metro review of Oklahoma City, OK (`regions/pilot/okc_review/`: diagnostics, draft builder, naming
pass, review page https://claude.ai/artifact/SFArQjAkUfx95iA6VsqbDn). The owner asked for all four first-pass proposals
to be drafted and saved the verdict "draft, all names". Edits in `regions/pilot/out76/edits/a_oklahomacity.csv`
(`okc_review/to_edits.py`), checked and applied by `fix76.py` (71 edits, 0 errors, 0 new problems).

**What changed**
- **Sub-metros (2, was none; the mid-size rule, county sectors):** Oklahoma County, Logan & Lincoln (`36420-S01`, 913k,
  three districts; Oklahoma County holds 54% of the metro) and Cleveland, Canadian, Grady & McClain (`36420-S02`, 600k,
  two districts).
- **Districts (5, was 4):** the Oklahoma City district (564k, vote spread 23.5) in two: Oklahoma City: West & Northwest
  (287k, 16.8: Bethany, Warr Acres, the Northwest and Wheatland) and Oklahoma City: Central, North & Southeast (277k,
  24.0).
- **Sub-districts (18, was 17):** Spencer & Nicoma Park moves to Midwest City & Del City (98k), so Choctaw, Harrah & Jones
  (53k) goes from vote spread 37.3 to 5.4; Norman & Noble (170k, 28.5) splits into Norman (102k, 12.5) and East Norman &
  Noble (53k), and far southeast Oklahoma City joins Oklahoma City: South & Far Southeast (83k).
- **Names:** all 59 briefed community names replaced (one naming agent): both "Newalla" areas corrected (the west one is
  Oklahoma City (Sooner Road)); Logan County's "Lakeview" and Lincoln County's "Payson" areas take their towns (Crescent &
  Cashion, Waterloo, Langston & Coyle; Meeker, Wellston & Carney, Prague); compass names in Oklahoma City become
  neighbourhoods, lakes and roads; 42 flagged for a local check.

**Install** (`install76.sh`: `prep76.py`, `release30.py` with `GEO_VERSION=3.45 PILOT_OUT=out76r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 187 tracts changed piece; frozen as pieces release 3.45. Result: 186
sub-metros, 707 districts (704 outside Puerto Rico), 2,220 sub-districts, 13,681 community areas, 3,651 atlas units
(3,573 outside Puerto Rico: 2,957 counties whole and 187 counties as 616 pieces).

**Downstream** as in 3.44 (`OLD_RELEASE=3.44 NEW_RELEASE=3.45`, old units in `regions/pilot/base344/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (2 re-cut units); indicator checks passed; every change falls in the Oklahoma City metro (5 community areas changed parent; 59 renamed; all 84 areas now carry a sub-metro); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v574-v580 (seven parts, the viewer code last), 2026-12-31.

## Geography release 3.44 (2026-12-31): the Milwaukee review

Source: the metro-by-metro review of Milwaukee-Waukesha, WI (`regions/pilot/mke_review/`: diagnostics, draft builder,
naming pass, review page https://claude.ai/artifact/BtfVW5XG11gs3QAQ9d6XM4). The owner asked for all four first-pass
proposals to be drafted and saved the verdict "draft, all names". Edits in `regions/pilot/out75/edits/a_milwaukee.csv`
(`mke_review/to_edits.py`), checked and applied by `fix75.py` (46 edits, 0 errors, 0 new problems).

**What changed**
- **Sub-metros (2, was none; the mid-size rule, county sectors):** Milwaukee County (`33340-S01`, 924k, four districts;
  59% of the metro) and Waukesha, Ozaukee & Washington (`33340-S02`, 651k, two districts).
- **Districts (6, was 4):** the City of Milwaukee district (562k, vote spread 23.0) in three: Milwaukee: North & Northwest
  Side (222k, 15.2), Milwaukee: East Side & North Shore (213k, 16.6: the East Side, Riverwest and Midtown with
  Shorewood, Whitefish Bay, Fox Point, Glendale and Brown Deer) and Milwaukee: South Side (195k, 17.9). Washington &
  Ozaukee Counties (234k, 17.3) without the North Shore, in place of Washington, Ozaukee & North Shore (302k, 35.2).
  Sub-districts unchanged.
- **Names:** 36 community names replaced, of 43 briefed (one naming agent): four Milwaukee names that pointed to the wrong
  neighbourhood corrected (Downtown & Third Ward; Havenwoods and Thurston Woods; Sherman Park and Lincoln Creek split at
  Capitol Dr; Clarke Square and Muskego Way split at Greenfield Ave); West Allis areas take parks and landmarks; 23
  flagged for a local check.

**Install** (`install75.sh`: `prep75.py`, `release30.py` with `GEO_VERSION=3.44 PILOT_OUT=out75r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 227 tracts changed piece; frozen as pieces release 3.44. Result: 184
sub-metros, 706 districts (703 outside Puerto Rico), 2,219 sub-districts, 13,681 community areas, 3,650 atlas units
(3,572 outside Puerto Rico: 2,957 counties whole and 187 counties as 615 pieces).

**Downstream** as in 3.43 (`OLD_RELEASE=3.43 NEW_RELEASE=3.44`, old units in `regions/pilot/base343/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (3 re-cut units); indicator checks passed; every change falls in the Milwaukee metro (no community area changed parent; 36 renamed; all 99 areas now carry a sub-metro); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v567-v573 (seven parts, the viewer code last), 2026-12-31.

## Geography release 3.43 (2026-12-31): the Providence review

Source: the metro-by-metro review of Providence-Warwick, RI-MA (`regions/pilot/pvd_review/`: diagnostics, draft builder,
naming pass, review page https://claude.ai/artifact/L6p9yqJuNfYt3LuEMrezU6). The owner asked for all four first-pass
proposals to be drafted and saved the verdict "draft, all names". Edits in `regions/pilot/out74/edits/a_providence.csv`
(`pvd_review/to_edits.py`), checked and applied by `fix74.py` (61 edits, 0 errors, 2 new problems, both expected: the
water-bound East Bay, Newport & East Providence district in pieces, as the Newport district was; Johnston, North
Providence & the Northwest at 143k, under the fix check's 160k district minimum and above the installer's 100k floor).

**What changed**
- **Sub-metros (2, was none; the mid-size rule, split by the state line):** Rhode Island (`39300-S01`, 1.11M, five
  districts: the whole state) and Southeastern Massachusetts (`39300-S02`, 594k, two districts: Bristol County).
- **Districts (7, was 5):** the two cross-border districts are redrawn by the state line: Attleboro, Taunton & Seekonk
  (289k, vote spread 10.5, one piece) and Fall River, New Bedford & Dartmouth (304k, 10.1) in Massachusetts; East Bay,
  Newport & East Providence (181k, 11.1) and Providence & Cranston (280k) in Rhode Island, in place of SouthCoast & Newport
  (388k, 15.3, compactness 0.11) and Attleboro, Taunton & East Bay (339k, 13.3). Northern Rhode Island is split into
  Pawtucket, Lincoln, Cumberland & Woonsocket (206k, 14.7) and Johnston, North Providence & the Northwest (144k, 11.8), in
  place of Pawtucket, Woonsocket & Smithfield (350k, 19.2). Sub-districts unchanged.
- **Names:** 48 community names replaced, of 54 briefed (one naming agent): Providence's East Side takes official
  neighbourhoods; city compass names become villages and neighbourhoods (Knightsville, Edgewood, Pawtuxet & Lakewood,
  Oakland Beach & Conimicut, Darlington, Riverside, Flint, Highlands, Maplewood, Far North End); repeated neighbourhood
  names carry a qualifier (West End (Buttonwood Park), South End (Kennedy Park), North End (Lund's Corner)); 30 flagged
  for a local check.

**Install** (`install74.sh`: `prep74.py`, `release30.py` with `GEO_VERSION=3.43 PILOT_OUT=out74r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 145 tracts changed piece; frozen as pieces release 3.43. Result: 182
sub-metros, 704 districts (701 outside Puerto Rico), 2,219 sub-districts, 13,681 community areas, 3,649 atlas units
(3,571 outside Puerto Rico: 2,957 counties whole and 187 counties as 614 pieces).

**Downstream** as in 3.42 (`OLD_RELEASE=3.42 NEW_RELEASE=3.43`, old units in `regions/pilot/base342/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (4 re-cut units); indicator checks passed; every change falls in the Providence metro (no community area changed parent; 48 renamed; all 100 areas now carry a sub-metro); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v560-v566 (seven parts, the viewer code last), 2026-12-31.

## Geography release 3.42 (2026-12-30): the Jacksonville review

Source: the metro-by-metro review of Jacksonville, FL (`regions/pilot/jax_review/`: diagnostics, draft builder, naming
pass, review page https://claude.ai/artifact/EFHyqfi765DFYDSWhAza5d). The owner asked for all four first-pass proposals
to be drafted and saved the verdict "draft, all names". Edits in `regions/pilot/out73/edits/a_jacksonville.csv`
(`jax_review/to_edits.py`), checked and applied by `fix73.py` (55 edits, 0 errors, 0 new problems).

**What changed**
- **Sub-metros (2, was none; the mid-size rule, county sectors):** Jacksonville, Nassau & Baker (`27260-S01`, 1.20M, four
  districts; Duval County holds 60% of the metro) and St. Johns & Clay (`27260-S02`, 586k, two districts), which meet
  across the St. Johns River. Nassau and Baker are too small for a sub-metro of their own.
- **Districts (6, was 5):** Southside, Mandarin & Baymeadows (310k, vote spread 11.3) and Arlington, Sandalwood & the
  Beaches (278k, 10.8), in place of Southside, Arlington & the Beaches (588k, 11.1). Nassau, Baker & North Jacksonville
  (189k, 27.3 from 31.0) takes Oceanway & The Cape; Jacksonville: Downtown & Westside comes to 422k.
- **Sub-districts (16, was 17):** the scattered West Jacksonville & Baker County (83k, vote spread 37.7) is dissolved:
  Baker County joins Nassau County (Nassau & Baker Counties, 137k); West Jacksonville joins Crystal Springs & Normandy;
  Highlands and Biscayne Terrace join Downtown (Jacksonville: Downtown & Highlands, 168k); Oceanway and The Cape form
  Jacksonville: Oceanway & The Cape (53k).
- **Names:** 32 community names replaced, of 37 briefed (one naming agent); 25 flagged for a local check (the Northside
  areas, the Fruit Cove and Blacks Ford pieces in St. Johns, rural Baker and Nassau); "St. Augustine Shores & St.
  Augustine South" cut to St. Augustine Shores for length.

**Install** (`install73.sh`: `prep73.py`, `release30.py` with `GEO_VERSION=3.42 PILOT_OUT=out73r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 130 tracts changed piece; frozen as pieces release 3.42. Result: 180
sub-metros, 702 districts (699 outside Puerto Rico), 2,219 sub-districts, 13,681 community areas, 3,647 atlas units
(3,569 outside Puerto Rico: 2,957 counties whole and 187 counties as 612 pieces).

**Downstream** as in 3.41 (`OLD_RELEASE=3.41 NEW_RELEASE=3.42`, old units in `regions/pilot/base341/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (4 re-cut units); indicator checks passed; every change falls in the Jacksonville metro's counties (9 community areas changed parent, 32 renamed, all 102 areas now carry a sub-metro); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v553-v559 (seven parts, the viewer code last), 2026-12-30.

## Geography release 3.41 (2026-12-30): the Virginia Beach review

Source: the metro-by-metro review of Virginia Beach-Chesapeake-Norfolk, VA-NC (`regions/pilot/vab_review/`: diagnostics,
draft builder, naming pass, review page https://claude.ai/artifact/Wiwgj1CN2VBEvGA7p4Zw1k). The owner asked for all four
first-pass proposals to be drafted and saved the verdict "draft, all names". Edits in
`regions/pilot/out72/edits/a_virginiabeach.csv` (`vab_review/to_edits.py`), checked and applied by `fix72.py` (56 edits,
0 errors, 0 new problems).

**What changed**
- **Sub-metros (2, was none; the mid-size rule, divided by the water):** Hampton Roads Southside (`47260-S01`, 1.24M, four
  districts: Norfolk, Virginia Beach, Chesapeake, Portsmouth, Suffolk, Isle of Wight and Surry, and Currituck, Camden and
  Gates in North Carolina) and Hampton Roads Peninsula (`47260-S02`, 553k, two districts: Newport News, Hampton, Poquoson,
  York, Williamsburg, James City, Gloucester and Mathews). Hampton & Poquoson already had two detached pieces.
- **Districts (6, was 5):** Portsmouth & North Chesapeake (284k, vote spread 17.9) and Suffolk, Great Bridge & Currituck
  (275k, 28.9: Suffolk, Grassfield, Great Bridge, Isle of Wight and Surry, and the North Carolina counties), in place of
  Chesapeake, Portsmouth & Suffolk (505k, 26.0); Virginia Beach (454k, the city alone; compactness 0.47 from 0.11) without
  the North Carolina counties. Largest district 508k to 454k. Sub-districts unchanged.
- **Names:** 47 community names replaced, of 48 briefed (one naming agent): old qualifiers that pointed elsewhere were
  corrected (Shea Terrace holds Olde Towne and Park View; Ashley Woods is Greenbrier; Yadkin is Bowers Hill; "Far
  Northwest Chesapeake" is Western Branch; north and northeast Chesapeake are South Norfolk and Indian River); Prentis
  Park spelled as the city does; Hampton areas use the city's neighbourhood districts; 31 flagged for a local check.

**Install** (`install72.sh`: `prep72.py`, `release30.py` with `GEO_VERSION=3.41 PILOT_OUT=out72r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 61 tracts changed piece; frozen as pieces release 3.41. Result: 178
sub-metros, 701 districts (698 outside Puerto Rico), 2,220 sub-districts, 13,681 community areas, 3,646 atlas units
(3,568 outside Puerto Rico: 2,957 counties whole and 187 counties as 611 pieces).

**Downstream** as in 3.40 (`OLD_RELEASE=3.40 NEW_RELEASE=3.41`, old units in `regions/pilot/base340/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (2 re-cut units); indicator checks passed; no community area changed parent (all 92 Hampton Roads areas now carry a sub-metro; 47 renamed); no list place moved; all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v546-v552 (seven parts, the viewer code last), 2026-12-30.

## Geography release 3.40 (2026-12-30): the San Jose review

Source: the metro-by-metro review of San Jose-Sunnyvale-Santa Clara, CA (`regions/pilot/sjc_review/`: diagnostics, draft
builder, naming pass, review page https://claude.ai/artifact/BmLcojRHsA1Q7VFMSYV46L). The owner asked for both
first-pass proposals to be drafted; the review page's saved verdict did not reach its store, so the owner gave the
verdict in the session: "Draft, all names". Edits in `regions/pilot/out71/edits/a_sanjose.csv` (`sjc_review/to_edits.py`),
checked and applied by `fix71.py` (75 edits, 0 errors, 0 new problems).

**What changed**
- **Sub-metros:** none, as before: Santa Clara County holds about 97% (the mid-size rule's single-county case).
- **Districts (7, was 6):** San Jose: Downtown, Berryessa & Milpitas (315k, vote spread 14.2: Downtown and Japantown,
  Berryessa and North San Jose, and Milpitas) and East San Jose (274k, 7.2: Alum Rock and Mayfair, Tully and Yerba
  Buena), in place of San Jose: Downtown, East Side & Milpitas (589k). Largest district 589k to 403k (South San Jose &
  Willow Glen, unchanged). Sub-districts unchanged.
- **Names:** 73 community names replaced, of 74 briefed (two naming agents: San Jose's sub-districts; the rest of the
  valley): Cambrian's pieces became Cambrian Park, Cambrian (Leigh High) and Cambrian (Branham Lane); split neighbourhoods
  take road or park qualifiers (Willow Glen, Santa Teresa, Berryessa, Sunnyvale); the bayfront area is Shoreline &
  Alviso; "Old Quarry", given as an example in the naming instructions, could not be confirmed and was not used; 61
  flagged for a local check (neighbourhood maps could not be opened from the session).

**Install** (`install71.sh`: `prep71.py`, `release30.py` with `GEO_VERSION=3.40 PILOT_OUT=out71r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 125 tracts changed piece; frozen as pieces release 3.40 (release numbers
compare as whole numbers, so 3.40 follows 3.39). Result: 176 sub-metros, 700 districts (697 outside Puerto Rico), 2,220
sub-districts, 13,681 community areas, 3,645 atlas units (3,567 outside Puerto Rico: 2,958 counties whole and 186
counties as 609 pieces).

**Downstream** as in 3.39 (`OLD_RELEASE=3.39 NEW_RELEASE=3.40`, old units in `regions/pilot/base339/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (2 re-cut units); indicator checks passed; no community area changed parent (73 San Jose areas renamed); no list place moved; all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v539-v545 (seven parts, the viewer code last), 2026-12-30.

## Geography release 3.39 (2026-12-30): the Cleveland review

Source: the metro-by-metro review of Cleveland, OH (`regions/pilot/cle_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/TEbK42PSsJ12yKMeDdXfkR). The owner asked for all three first-pass proposals to be
drafted and saved the verdict "draft, all names". Edits in `regions/pilot/out70/edits/a_cleveland.csv`
(`cle_review/to_edits.py`), checked and applied by `fix70.py` (42 edits, 0 errors, 0 new problems; two notes for
unpeopled Lake Erie tracts).

**What changed**
- **Sub-metros (3, was none; the mid-size rule, Cuyahoga County holding 57%):** Cleveland & Cuyahoga County (`17410-S01`,
  1.23M, four districts), Lake, Geauga & Ashtabula (`17410-S02`, 425k) and Lorain & Medina (`17410-S03`, 508k). Every
  district already kept to county lines.
- **Districts (8, was 7):** Lake County (232k, vote spread 10.5) and Geauga & Ashtabula Counties (192k, 16.1), in place of
  Lake, Geauga & Ashtabula (425k). Largest district 425k to 373k (Euclid, the Heights & Solon, unchanged). Sub-districts
  unchanged. The City of Cleveland district (365k, compactness 0.13) stays whole on the city line.
- **Names:** 32 community names replaced, of 40 briefed (one naming agent): the four Ashtabula County areas were placed on
  the township grid (Roaming Shores & Windsor, Andover & Orwell, Saybrook & Austinburg, Kingsville & Pierpont; low
  confidence); Brooklyn Centre & Old Brooklyn and Old Brooklyn (Metroparks Zoo); Downtown Lakewood, Lakewood (Birdtown)
  and Lakewood (Clifton Park); 32 flagged for a local check.

**Install** (`install70.sh`: `prep70.py`, `release30.py` with `GEO_VERSION=3.39 PILOT_OUT=out70r`, release, units, pops,
`check_metros.py`; the repair moved nothing). No tract changed piece (the split follows county lines); frozen as pieces
release 3.39. Result: 176 sub-metros, 699 districts (696 outside Puerto Rico), 2,220 sub-districts, 13,681 community
areas, 3,644 atlas units (3,566 outside Puerto Rico: 2,958 counties whole and 186 counties as 608 pieces).

**Downstream** as in 3.38 (`OLD_RELEASE=3.38 NEW_RELEASE=3.39`, old units in `regions/pilot/base338/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (no re-cut units); indicator checks passed; no community area changed parent (all 120 Cleveland areas now carry a sub-metro; 32 renamed); no list place moved; all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v535-v538 (four parts, the viewer code last), 2026-12-30.

## Geography release 3.38 (2026-12-30): the Nashville review

Source: the metro-by-metro review of Nashville-Davidson--Murfreesboro--Franklin, TN (`regions/pilot/bna_review/`:
diagnostics, draft builder, naming pass, review page https://claude.ai/artifact/BbrqWByQYoGKR9tebeYw8q). The owner asked
for all five first-pass proposals to be drafted and saved the verdict "draft, all names". Edits in
`regions/pilot/out69/edits/a_nashville.csv` (`bna_review/to_edits.py`), checked and applied by `fix69.py` (93 edits,
0 errors, 0 new problems).

**What changed**
- **Sub-metros (3, was none; the mid-size rule, Davidson County holding 34%):** Nashville & Davidson County (`34980-S01`,
  735k, two districts), Rutherford, Wilson, Sumner & Robertson (`34980-S02`, 945k, three districts, with Cannon, Macon,
  Smith and Trousdale; it curves from north of Nashville round the east to the southeast) and Williamson, Maury, Dickson &
  Cheatham (`34980-S03`, 518k, with Hickman; it curves from the west round the south).
- **Districts (7, was 5):** Central Nashville, Bellevue & Madison (390k, vote spread 19.9) without Cheatham County (was
  433k, 30.6); Sumner & Robertson Counties (307k) and Lebanon, Mount Juliet & Carthage (236k: Wilson County with Lafayette,
  Carthage and Hartsville), in place of Sumner, Wilson & Robertson (543k); Brentwood, Franklin & Spring Hill (246k,
  Williamson County, 10.2) and Columbia, Dickson & Cheatham (272k, 9.8), in place of Williamson, Maury & Dickson (475k).
  Largest district 543k to 402k (Rutherford County, unchanged). Sub-districts unchanged.
- **Names:** 82 community names replaced, of 84 briefed (two naming agents: Davidson County; outer counties): the two
  South Nashville names were swapped (Woodbine; Glencliff); Antioch's areas take Antioch, Priest Lake, Antioch (Bell Road)
  and Antioch (Hobson Pike); crossroads names (Crescent, Two Hills, Neapolis, Greenwood, Williams, South Tunnel,
  Fairfield) give way to CDPs and towns; outer areas were placed from their outlines where the brief's points were off; 53
  flagged for a local check.

**Install** (`install69.sh`: `prep69.py`, `release30.py` with `GEO_VERSION=3.38 PILOT_OUT=out69r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 46 tracts changed piece; frozen as pieces release 3.38. Result: 173
sub-metros, 698 districts (695 outside Puerto Rico), 2,220 sub-districts, 13,681 community areas, 3,644 atlas units
(3,566 outside Puerto Rico: 2,958 counties whole and 186 counties as 608 pieces).

**Downstream** as in 3.37 (`OLD_RELEASE=3.37 NEW_RELEASE=3.38`, old units in `regions/pilot/base337/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (2 re-cut units); indicator checks passed; no community area changed parent (only districts and sub-metros moved; all 117 Nashville areas now carry a sub-metro; 82 renamed); no list place moved; all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v528-v534 (seven parts, the viewer code last), 2026-12-30.

## Geography release 3.37 (2026-12-29): the Indianapolis review

Source: the metro-by-metro review of Indianapolis-Carmel-Greenwood, IN (`regions/pilot/ind_review/`: diagnostics, draft
builder, naming pass, review page https://claude.ai/artifact/QK3AKog3iMeoQmWZ5YXEQ5). The owner asked for all four
first-pass proposals to be drafted and saved the verdict "draft, all names". Edits in
`regions/pilot/out68/edits/a_indianapolis.csv` (`ind_review/to_edits.py`), checked and applied by `fix68.py` (61 edits,
0 errors, 0 new problems).

**What changed**
- **Sub-metros (3, was none; the mid-size rule, Marion County holding 45%):** Indianapolis & Marion County (`26900-S01`,
  992k, five districts), Hamilton, Madison & Hancock (`26900-S02`, 628k, with Tipton) and Hendricks, Boone, Johnson &
  Morgan (`26900-S03`, 585k, with Shelby and Brown; it wraps the west and south of Marion County, linked through Morgan).
- **Districts (9, was 8):** Carmel, Fishers & Westfield (294k, vote spread 7.8) and Noblesville, Anderson & Greenfield
  (334k, 15.8: Noblesville and Cicero, Anderson, Elwood and Hancock County), in place of Hamilton & Madison (537k);
  Indianapolis: Far Eastside & Lawrence (212k, 18.2), all in Marion County, in place of East Indianapolis & Hancock County
  (303k, 36.6). Largest district 537k to 334k. Sub-districts unchanged.
- **Names:** 49 community names replaced, of 55 briefed (one naming agent): hamlet names (Gem, Wilbur, Candleglo Village,
  Idlewold, Mount Pleasant) give way to the towns residents know (Mt. Comfort, New Palestine, Edinburgh & Trafalgar and
  others); "Bargersville (North)" is Center Grove; the two "West" Lawrence areas lie in the Indianapolis balance (Devington;
  Lawrence Township (Skiles Test)); 43 flagged for a local check.

**Install** (`install68.sh`: `prep68.py`, `release30.py` with `GEO_VERSION=3.37 PILOT_OUT=out68r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 57 tracts changed piece; frozen as pieces release 3.37. Result: 170
sub-metros, 696 districts (693 outside Puerto Rico), 2,220 sub-districts, 13,681 community areas, 3,643 atlas units
(3,565 outside Puerto Rico: 2,959 counties whole and 185 counties as 606 pieces).

**Downstream** as in 3.36 (`OLD_RELEASE=3.36 NEW_RELEASE=3.37`, old units in `regions/pilot/base336/`), both parts with
the dated adviser feed.

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (2 re-cut units); indicator checks passed; no community area changed parent (only districts and sub-metros moved; all 108 Indianapolis areas now carry a sub-metro; 49 renamed); no list place moved; all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v521-v527 (seven parts, the viewer code last), 2026-12-29.

## Geography release 3.36 (2026-12-29): the Columbus review

Source: the metro-by-metro review of Columbus, OH (`regions/pilot/cmh_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/2BPUSzzThRNBMVL6NLdYNs). The owner asked for all six first-pass proposals to be
drafted and saved the verdict "draft, all names". Edits in `regions/pilot/out67/edits/a_columbus.csv`
(`cmh_review/to_edits.py`), checked and applied by `fix67.py` (92 edits, 0 errors). The first check found two new
sub-districts under the 35k floor by the installer's measure (Reynoldsburg 33k; Morrow County 33k), so Eastland/Brice joins
Reynoldsburg (Reynoldsburg & Brice) and Galena & Harlem Township stays with Morrow (Morrow County & Galena). One problem
remains and was accepted with the draft: Marysville, London & Plain City (Union and Madison counties) is 120k, under the
160k district band and above the 100k floor.

**What changed**
- **Sub-metros (3, was none; the mid-size rule, Franklin County holding 61%):** Columbus & Franklin County (`18140-S01`,
  1.40M, five districts), Delaware, Union, Madison & Morrow (`18140-S02`, 372k) and Licking, Fairfield & Southern Counties
  (`18140-S03`, 468k: Licking, Fairfield, Pickaway, Hocking and Perry; the five county names exceed the 44-character limit).
- **Districts (9, was 7):** Columbus: Downtown, Linden & Near East (219k, compactness 0.30) and Columbus: East & South Sides
  (332k, with Whitehall, Bexley, Reynoldsburg and Groveport; 0.48), in place of Columbus: Downtown, East & South Sides
  (481k, 0.25): the South Side sits with the East Side because both districts come out more compact; Delaware & Morrow
  Counties (252k) and Marysville, London & Plain City (120k), in place of Delaware, Union & Madison (372k): Morrow does not
  touch Union; Licking County (186k) without Reynoldsburg; Lancaster, Circleville & Hocking (282k) without Canal Winchester
  & Groveport. Largest district 481k to 332k.
- **Sub-districts:** Reynoldsburg & Brice (new); South Side, Groveport & Canal Winchester (Canal Winchester & Groveport,
  under the 35k floor, joins the South Side; vote spread 34.5, the metro's widest); Delaware & Rural Delaware County;
  Morrow County & Galena; Pataskala, Johnstown & Granville.
- **Names:** 71 community names replaced, of 76 briefed (two naming agents: Franklin County; outer counties): mechanical
  base names stood for larger areas ("Parrott Village" is Richwood, Milford Center & Unionville Center, and Raymond & Allen
  Township; "Darbyville" is Williamsport & New Holland and Commercial Point; "Dumontville" is Lithopolis & Bloom Township,
  Carroll & Greenfield Township, and Bremen & Pleasantville); Columbus neighbourhood names replace compass labels (Old North
  Columbus, Short North & Victorian Village, Fifth by Northwest, Forest Park, Sharon Woods, Worthington Hills); 60 flagged
  for a local check.

**Install** (`install67.sh`: `prep67.py`, `release30.py` with `GEO_VERSION=3.36 PILOT_OUT=out67r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 150 tracts changed piece; frozen as pieces release 3.36. Result: 167
sub-metros, 695 districts (692 outside Puerto Rico), 2,220 sub-districts, 13,681 community areas, 3,642 atlas units
(3,564 outside Puerto Rico: 2,960 counties whole and 184 counties as 604 pieces).

**Downstream** as in 3.35 (`OLD_RELEASE=3.35 NEW_RELEASE=3.36`, old units in `regions/pilot/base335/`). The second part
first ran without the dated adviser feed (`IAPD_FEED`) and stopped at the list places; its remaining steps were run again
with it.

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (2 re-cut units); indicator checks passed; community-area parents changed only in Columbus (5 areas moved; all 123 now carry a sub-metro; 71 renamed); list places moved only within Columbus (Rickenbacker airport, LCK, into South Side, Groveport & Canal Winchester); all 33 app checks and all 78 page tests at 1440 and 390 px passed. The Metro Viewer's comparison note for districts outside Puerto Rico read 670 since release 3.25; it now reads 692. Published as atlas v514-v520 (seven parts, the viewer code last), 2026-12-29.

## Geography release 3.35 (2026-12-29): the Kansas City review

Source: the metro-by-metro review of Kansas City, MO-KS (`regions/pilot/kc_review/`: diagnostics, draft builder, naming
pass, review page https://claude.ai/artifact/DhBShQVcoBS6dZoKhiEyo9). The owner asked for all five first-pass proposals to
be drafted and saved the verdict "draft, all names". Edits in `regions/pilot/out66/edits/a_kansascity.csv`
(`kc_review/to_edits.py`), checked and applied by `fix66.py` (72 edits, 0 errors, 0 new problems).

**What changed**
- **Sub-metros (3, was none; the mid-size rule):** Kansas Side (`28140-S01`, 938k: Johnson, Wyandotte, Leavenworth and Miami
  counties), Kansas City & the Northland (`28140-S02`, 752k) and Eastern Jackson & Cass (`28140-S03`, 581k).
- **Districts (7, was 5):** Overland Park, Leawood & Prairie Village (304k, vote spread 14.1) and Olathe, Lenexa & Shawnee
  (379k, with Gardner and Miami County), in place of Overland Park, Olathe & Lenexa (613k, 21.3); Independence, Raytown &
  Blue Springs (301k) and Lee's Summit & Cass County (280k), in place of Eastern Jackson & Cass Counties (581k, compactness
  0.25); Kansas City, Kansas & Leavenworth (255k, vote spread 30.9, up from 27.7 without Shawnee). Largest district 613k to
  434k (the Northland, unchanged).
- **Names:** 60 community names replaced, of 63 briefed (one naming agent): KCK's "Downtown Kansas City (North)" and
  "(Central)" lie south of the Kansas River (Armourdale; Rosedale & Argentine) and "North KCK" holds downtown KCK (Downtown
  KCK & Strawberry Hill); "East Shawnee: Lake Quivira (Southwest)" is Lenexa City Center; 43 flagged for a local check.

**Install** (`install66.sh`: `prep66.py`, `release30.py` with `GEO_VERSION=3.35 PILOT_OUT=out66r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 263 tracts changed piece; frozen as pieces release 3.35. Result: 164
sub-metros, 693 districts (690 outside Puerto Rico), 2,220 sub-districts, 13,681 community areas, 3,643 atlas units
(3,565 outside Puerto Rico: 2,960 counties whole and 184 counties as 605 pieces).

**Downstream** as in 3.34 (`OLD_RELEASE=3.34 NEW_RELEASE=3.35`, old units in `regions/pilot/base334/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (4 re-cut units); indicator checks passed; community-area parents and names changed only in Kansas City (all 132 areas, which now carry a sub-metro; 60 renamed); no list place moved; all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v507-v513 (seven parts, the viewer code last), 2026-12-29.

## Geography release 3.34 (2026-12-29): the Cincinnati review

Source: the metro-by-metro review of Cincinnati, OH-KY-IN (`regions/pilot/cin_review/`: diagnostics, draft builder, naming
pass, review page https://claude.ai/artifact/EbrwcbFx7fdkf9MeeL7ear). The owner asked for all five first-pass proposals to
be drafted and saved the verdict "draft, all names". Edits in `regions/pilot/out65/edits/a_cincinnati.csv`
(`cin_review/to_edits.py`), checked and applied by `fix65.py` (52 edits, 0 errors, 0 new problems).

**What changed**
- **Sub-metros (3, was none; the mid-size rule):** Cincinnati, Clermont & Dearborn (`17140-S01`, 1.18M: Hamilton County,
  Clermont and Brown, Dearborn County IN), Butler & Warren Counties (`17140-S02`, 657k) and Northern Kentucky
  (`17140-S03`, 475k).
- **Districts (9, was 7):** Covington, Newport & Campbell County (271k) and Boone County & Rural Northern Kentucky (204k),
  in place of Northern Kentucky (475k, vote spread 22.1); Northern Hamilton County (191k: Forest Park, Reading,
  Sharonville) and Eastern Hamilton County (238k: Anderson, Indian Hill, Blue Ash, with Hyde Park, Norwood and Madisonville
  from the city district), in place of Blue Ash, Forest Park & Anderson (328k, compactness 0.19); Cincinnati 346k to 245k.
  Largest district 475k to 400k (Butler County, unchanged).
- **Sub-districts (28, was 30):** Reading, Sharonville & Springdale (81k) and Florence, Burlington & Hebron (106k), in place
  of Sharonville & Springdale (30k) and Hebron & Francisville (34k), both under the 35k minimum.
- **Names:** 32 community names replaced, of 35 briefed (one naming agent): names that pointed to the wrong place
  corrected ("South Lebanon" to Hamilton Township (Maineville), "Lebanon (East)" to Turtlecreek Township, "Union (East)" to
  Richwood, "Montgomery (East)" to Symmes Township); 24 flagged for a local check.

**Install** (`install65.sh`: `prep65.py`, `release30.py` with `GEO_VERSION=3.34 PILOT_OUT=out65r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 190 tracts changed piece; frozen as pieces release 3.34. Result: 161
sub-metros, 691 districts (688 outside Puerto Rico), 2,220 sub-districts, 13,681 community areas, 3,642 atlas units
(3,564 outside Puerto Rico: 2,960 counties whole and 184 counties as 604 pieces).

**Downstream** as in 3.33 (`OLD_RELEASE=3.33 NEW_RELEASE=3.34`, old units in `regions/pilot/base333/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (3 re-cut units); indicator checks passed; community-area parents and names changed only in Cincinnati (all 130 areas, which now carry a sub-metro; 32 renamed); list places moved only within Cincinnati (CVG airport and the East Bend plant with Hebron into Florence, Burlington & Hebron); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v500-v506 (seven parts, the viewer code last), 2026-12-29.

## Geography release 3.33 (2026-12-28): the Las Vegas review

Source: the metro-by-metro review of Las Vegas-Henderson-North Las Vegas, NV (`regions/pilot/lvs_review/`: diagnostics,
draft builder, naming pass, review page https://claude.ai/artifact/TvFze4ThtFiBQdSCNWQ1NZ). Las Vegas is one county and
keeps no sub-metros under the mid-size rule. The owner asked for all four first-pass proposals to be drafted; the verdict
"draft, all names" was saved on the Austin review page by mistake and confirmed. Edits in
`regions/pilot/out64/edits/a_lasvegas.csv` (`lvs_review/to_edits.py`), checked and applied by `fix64.py` (143 edits, 0
errors, 0 new problems).

**What changed**
- **Districts (8):** Las Vegas: Downtown, Charleston & Rancho (366k) and Summerlin & Centennial Hills (326k, vote spread
  9.4), in place of Las Vegas: Downtown, Charleston & Summerlin (466k, 17.0) and Northwest Las Vegas (226k, one
  sub-district). Largest district 466k to 428k (Henderson, Boulder City & Rural Clark, unchanged).
- **Sub-districts (21):** Centennial Hills & Tule Springs (148k) and Rancho, Lone Mountain & Twin Lakes (77k), in place of
  Centennial Hills & Rancho (226k, over the 210k cap for metros under 2.5M); The Strip & Winchester (62k), in place of
  Northwest Paradise & Winchester (31k) and Winchester (30k), both under the 35k minimum.
- **Names:** 135 community names replaced, of 137 briefed (three naming agents: Las Vegas city and Summerlin; North Las
  Vegas and the east valley; Henderson, Paradise and the south valley): Summerlin's villages (Desert Shores, Sun City
  Summerlin, The Pueblo, Peccole Ranch, Skye Canyon), North Las Vegas's planned communities (Aliante, Eldorado, Craig
  Ranch, Palmer Ranch), Henderson's planning areas (Green Valley, Anthem, Inspirada); 98 flagged for a local check (Sunrise
  Manor, Paradise, Spring Valley and Enterprise rest on road or landmark qualifiers). Two names outside the brief look
  misplaced and were left as they are: "Downtown Henderson" sits on Seven Hills, and "Lake Las Vegas" appears to cover
  Cadence.

**Install** (`install64.sh`: `prep64.py`, `release30.py` with `GEO_VERSION=3.33 PILOT_OUT=out64r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 157 tracts changed piece; frozen as pieces release 3.33. Result unchanged in
count: 158 sub-metros, 689 districts (686 outside Puerto Rico), 2,222 sub-districts, 13,681 community areas, 3,641 atlas
units.

**Downstream** as in 3.32 (`OLD_RELEASE=3.32 NEW_RELEASE=3.33`, old units in `regions/pilot/base332/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (2 re-cut units); indicator checks passed; community-area parents and names changed only in Las Vegas (50 areas changed parent; 135 renamed); list places moved only within Las Vegas (MountainView Hospital to Rancho, Lone Mountain & Twin Lakes; Sunrise Hospital to The Strip & Winchester); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v493-v499 (seven parts, the viewer code last), 2026-12-28.

## Geography release 3.32 (2026-12-28): the Austin review

Source: the metro-by-metro review of Austin-Round Rock-San Marcos, TX (`regions/pilot/aus_review/`: diagnostics, draft
builder, naming pass, review page https://claude.ai/artifact/FA9iXqm8xWiUraEbpN7PYf). The owner asked for all six
first-pass proposals to be drafted and saved the verdict "draft, all names". Edits in
`regions/pilot/out63/edits/a_austin.csv` (`aus_review/to_edits.py`), checked and applied by `fix63.py` (117 edits, 0
errors). The first check found Georgetown & Jarrell in two pieces at tract level (Sun City, Berry Creek and Sonterra touch
the rest of Georgetown only at a point), so they became their own sub-district, and a name over 44 characters was shortened;
two small-size notes remain: Bastrop & Caldwell Counties (174k residents, 158k by the review checker's measure, under its
200k, above the installer's 100k) and Sun City, Berry Creek & Jarrell (55k residents, 49k by the installer's measure, under
the usual 50k).

**What changed**
- **Sub-metros (4, was 2), by sector:** Austin (`12420-S06`, 809k: Central & East Austin, North & Northwest Austin, South
  Austin & Montopolis), Williamson County (`12420-S05`, 750k), West Travis & Hays (`12420-S07`, 600k) and Eastern Travis,
  Bastrop & Caldwell (`12420-S08`, 462k), in place of Williamson & North Austin (1.42M, vote spread 29.6, holding Bastrop and
  Caldwell) and Central Austin & Hays (1.20M).
- **Districts (9, was 8):** Pflugerville, Manor & Del Valle (288k, vote spread 7.4) and Bastrop & Caldwell Counties
  (`12420-D24`, 174k), in place of Pflugerville, Manor & Bastrop (408k, 26.1); Central & East Austin (256k, with East Austin
  and Mueller), North & Northwest Austin (230k, with Jollyville and Northwest Hills), South Austin & Montopolis (324k) and
  Lake Travis, Oak Hill & West Lake Hills (295k). Average vote spread inside districts 16.3 to 12.7.
- **Sub-districts (25, was 23):** Georgetown, Santa Rita Ranch & Jarrell (263k) in three: Georgetown (81k), Sun City,
  Berry Creek & Jarrell (55k) and Liberty Hill & Santa Rita Ranch (93k), with the Hutto edge to Hutto & Taylor (112k); West
  Lake Hills and Lost Creek join Steiner Ranch & West Lake Hills (97k), leaving Oak Hill, Manchaca & Shady Hollow (86k).
- **Names:** 90 community names replaced, of 98 briefed (two naming agents: Travis County; Williamson, Hays, Bastrop and
  Caldwell): Georgetown's parts after their places (Downtown Georgetown, Sun City, Wolf Ranch, Teravista, Berry Creek &
  Serenada), Southwest Austin as Circle C Ranch, Cherry Creek and Texas Oaks & Buckingham Estates; 59 flagged for a local
  check (the large rural areas are least certain).

**Install** (`install63.sh`: `prep63.py`, `release30.py` with `GEO_VERSION=3.32 PILOT_OUT=out63r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 290 tracts changed piece; frozen as pieces release 3.32. Result: 158
sub-metros, 689 districts (686 outside Puerto Rico), 2,222 sub-districts, 13,681 community areas, 3,641 atlas units
(3,563 outside Puerto Rico: 2,960 counties whole and 184 counties as 603 pieces).

**Downstream** as in 3.31 (`OLD_RELEASE=3.31 NEW_RELEASE=3.32`, old units in `regions/pilot/base331/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (5 re-cut units); indicator checks passed; community-area shapes, parents and names changed only in Austin (115 areas; 90 renamed); list places moved only within Austin (Dimensional Fund Advisors to Steiner Ranch & West Lake Hills); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v486-v492 (seven parts, the viewer code last), 2026-12-28.

## Geography release 3.31 (2026-12-28): the Pittsburgh review

Source: the metro-by-metro review of Pittsburgh, PA (`regions/pilot/pit_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/UP1E74cq5372hxpAo1LvSi). The owner asked for all six first-pass proposals to be
drafted, then sent notes (Wilkinsburg to a Mon Valley & Eastern Suburbs district; Jefferson Hills, South Park and McKees
Rocks to South & West Hills; Plum out of the North Hills; New Kensington and Lower Burrell to the Allegheny Valley?), which
gave a revised draft, and saved the verdict "draft, all names" with three more moves: Adams, Connoquenessing and Jackson &
Zelienople to Cranberry; Penn & Meridian and Homeacre-Lyndora to Butler; Jefferson Hills back with Clairton. Edits in
`regions/pilot/out62/edits/a_pittsburgh.csv` (`pit_review/to_edits.py`), checked and applied by `fix62.py` (67 edits, 0
errors, 0 new problems).

**What changed**
- **Sub-metros (3, was none; the mid-size rule):** Allegheny County & New Kensington (`38300-S01`, 1.25M: Pittsburgh,
  North Hills & Allegheny Valley, Mon Valley & Eastern Suburbs, South & West Hills; it holds 28k of Westmoreland County,
  New Kensington & Arnold and Lower Burrell, across the river from the Allegheny Valley), Butler, Beaver, Lawrence &
  Armstrong (`38300-S02`, 514k) and Westmoreland, Washington & Fayette (`38300-S03`, 655k).
- **Districts (8):** Beaver & Lawrence Counties (250k) and Butler & Armstrong Counties (264k), in place of Beaver County,
  Moon & McKees Rocks (276k, crossing into Allegheny) and Butler, Lawrence & Armstrong (348k); Mon Valley & Eastern Suburbs
  (290k: McKeesport; Jefferson Hills, Clairton & Elizabeth; Wilkinsburg, Penn Hills & Swissvale; Monroeville & Plum), in
  place of Mon Valley & Wilkinsburg (206k); South & West Hills (326k, with Moon, Robinson & McKees Rocks and South Park);
  North Hills & Allegheny Valley (326k, with Bellevue & Avalon and New Kensington); Westmoreland & Fayette 425k.
- **Sub-districts (30, was 31):** McKees Rocks, Bellevue & Avalon dissolved (Stowe & McKees Rocks to Moon, Robinson &
  McKees Rocks; Bellevue & Avalon to Ross, Shaler & Bellevue); Penn Hills with Wilkinsburg, Swissvale & Turtle Creek
  (102k), Monroeville & Plum (57k); Fox Chapel, Harrison & New Kensington (129k), Murrysville, Vandergrift & Salem (60k);
  Butler County: Cranberry, Adams & Zelienople (78k), Butler, Middlesex & Buffalo (76k), Slippery Rock & Chicora (46k).
- **Names:** 31 community names replaced, of 42 briefed (two naming agents: Allegheny County; the outer counties):
  "Highland Park (West)" to Lawrenceville & Strip District, Penn Hills (Rosedale) and Penn Hills (Lincoln Park),
  "Neshannock Township & New Castle (West)" to Neshannock & New Wilmington, "West Sunbury (Southeast)" to Chicora &
  Karns City; 12 flagged for a local check.

**Install** (`install62.sh`: `prep62.py`, `release30.py` with `GEO_VERSION=3.31 PILOT_OUT=out62r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 278 tracts changed piece; frozen as pieces release 3.31. Result: 156
sub-metros, 688 districts (685 outside Puerto Rico), 2,220 sub-districts, 13,681 community areas, 3,641 atlas units
(3,563 outside Puerto Rico: 2,960 counties whole and 184 counties as 603 pieces).

**Downstream** as in 3.30 (`OLD_RELEASE=3.30 NEW_RELEASE=3.31`, old units in `regions/pilot/base330/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (5 re-cut units); indicator checks passed; community-area shapes, parents and names changed only in Pittsburgh (all 158 areas, which now carry a sub-metro; 31 renamed); list places moved only within Pittsburgh (Butler County Airport to Butler, Middlesex & Buffalo; the Port of Pittsburgh's share from the dissolved McKees Rocks sub-district to Ross, Shaler & Bellevue); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v479-v485 (seven parts, the viewer code last), 2026-12-28.

## Geography release 3.30 (2026-12-28): the Sacramento review, the first mid-size metro with sub-metros

Source: the metro-by-metro review of Sacramento-Roseville-Folsom, CA (`regions/pilot/sac_review/`: diagnostics, draft
builder, naming pass, review page https://claude.ai/artifact/433reJebF7e78sG3HzCX6d). The owner asked for all six
first-pass proposals to be drafted, then adopted sub-metros for mid-size metros (1.5-2.5M where a metro divides
naturally; 350k+ with two or more districts; `docs/specs/subregions-districts.md`), added to the draft as a seventh change,
and saved the verdict "draft, all names". Edits in `regions/pilot/out61/edits/a_sacramento.csv` (`sac_review/to_edits.py`),
checked and applied by `fix61.py` (145 edits, 0 errors, 1 new problem: South Lake Tahoe, a sub-district of 30k under the
usual 35k, as drafted: the basin sits across the Sierra). `check_metros.py` now treats a metro of 1.5-2.5M with sub-metros
as it does a 2.5M+ one (`MID_LO`, `MID_PLAN_LO`).

**What changed**
- **Sub-metros (3, was none):** Sacramento & Yolo County (`40900-S01`, 752k: the city's two districts and Yolo County across
  the river), Sacramento County Suburbs (`40900-S02`, 1.09M: Arden-Arcade, Rancho Cordova, Folsom and Elk Grove) and Placer &
  El Dorado Counties (`40900-S03`, 634k).
- **Districts (9, was 6):** Folsom, Citrus Heights & Orangevale (322k, with Fair Oaks and Carmichael) and Elk Grove & Galt
  (248k), in place of Elk Grove, Folsom & Florin (477k, compactness 0.18, in two parts); Arden-Arcade, North Highlands &
  Antelope (254k) and Rancho Cordova, Vineyard & Florin (267k), in place of Arden-Arcade, Rancho Cordova & Carmichael
  (614k); Sacramento: Downtown, Natomas & North (266k) and Sacramento: East, Oak Park & South (262k), in place of one city
  district of 528k (compactness 0.20). Largest district 614k to 442k (Placer County, unchanged).
- **Sub-districts (27):** South Lake Tahoe (30k) apart from Placerville, Diamond Springs & Pollock Pines (97k), in place of
  one with a vote spread of 24.1; Florin, Parkway & Lemon Hill (92k) in place of Florin (53k) and Parkway, Lemon Hill &
  Fruitridge (39k).
- **Names:** 123 community names replaced, of 125 briefed (two naming agents: Sacramento County; Placer, El Dorado and
  Yolo): Roseville, Rocklin and Lincoln after their planned communities (Westpark & Fiddyment Farm, Stanford Ranch &
  Whitney Ranch, Sun City Lincoln Hills), the "Auburn Lake Trails" areas as Cool & Pilot Hill and Georgetown & Garden
  Valley; 100 flagged for a local check (road placeholders in Natomas, the South Area, Citrus Heights, Antelope, North
  Highlands and Carmichael are weakest).

**Install** (`install61.sh`: `prep61.py`, `release30.py` with `GEO_VERSION=3.30 PILOT_OUT=out61r`, release, units, pops,
`check_metros.py`; the repair moved nothing). 363 tracts changed piece; frozen as pieces release 3.30. Result: 153
sub-metros, 688 districts (685 outside Puerto Rico), 2,221 sub-districts, 13,681 community areas, 3,641 atlas units
(3,563 outside Puerto Rico: 2,960 counties whole and 184 counties as 603 pieces).

**Downstream** as in 3.29 (`OLD_RELEASE=3.29 NEW_RELEASE=3.30`, old units in `regions/pilot/base329/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (6 re-cut units); indicator checks passed; community-area shapes, parents and names changed only in Sacramento (all 152 areas, which now carry a sub-metro; 123 renamed); list places moved only into Sacramento's new sub-districts (Lake Tahoe Airport to South Lake Tahoe); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v472-v478 (seven parts, the viewer code last), 2026-12-28.

## Geography release 3.29 (2026-12-28): the Portland review

Source: the metro-by-metro review of Portland-Vancouver-Hillsboro, OR-WA (`regions/pilot/pdx_review/`: diagnostics,
draft builder, naming pass, review page https://claude.ai/artifact/LWPSbAmBAmZvDVe6z8mjVL). The owner asked for all six
first-pass proposals to be drafted and saved the verdict "draft, all names". Edits in
`regions/pilot/out60/edits/a_portland.csv` (`pdx_review/to_edits.py`), checked and applied by `fix60.py` (92 edits, 0
errors, 0 new problems). The install's `check_metros.py` failed one size check, Clackamas County as a sub-metro of 430k
with one district under the 450k floor; the owner chose to allow it as a named exception (`SM_EXCEPT` in
`check_metros.py`), after which every check passed.

**What changed**
- **Sub-metros (4, was 3), by county:** Portland (787k), Washington County & Yamhill (781k), Clackamas County
  (`38900-S04`, 430k, one district, the named exception) and Clark County & Vancouver (545k), in place of Washington &
  Clackamas Counties (1.21M, compactness 0.23).
- **Districts (8, was 5):** Portland in three: Downtown, North & Inner Northeast (254k, vote spread 5.8), Southeast &
  Central Northeast (`38900-D14`, 232k) and East Portland & Gresham (301k), in place of Westside & Southeast (362k) and
  Gresham, East & North Portland (425k, 28.3, compactness 0.20); Washington County in two: Beaverton, Tigard, Tualatin &
  Bethany (445k) and Hillsboro, Forest Grove, Yamhill & Columbia (`38900-D12`, 336k), in place of Washington & Yamhill
  Counties (781k, 23.2); Clark County in two: Vancouver, Camas & Washougal (271k) and Hazel Dell, Battle Ground & Skamania
  (`38900-D13`, 274k), in place of Clark, Skamania & Columbia (545k, whose name claimed Columbia County). Average vote
  spread inside districts 21.8 to 16.4; largest district 781k to 445k.
- **Sub-districts (24, was 22):** Portland: Inner Southeast & Lents (140k) apart from Central Northeast (91k:
  Irvington, Laurelhurst, Roseway, North Tabor); Lake Oswego & West Linn (82k) apart from Oregon City, Wilsonville & Canby
  (88k), in place of one of 170k (vote spread 19.9).
- **Names:** 77 community names replaced, of 81 briefed (two naming agents: the Oregon counties; Clark and Skamania
  counties): Portland's parts after its neighbourhood associations (Kerns & Buckman, Hosford-Abernethy & Brooklyn,
  Montavilla & Madison South, Arbor Lodge & Kenton), names that pointed to the wrong place corrected ("Southwest
  Hillsboro" to Hillsboro (Glencoe), "Hockinson (West)" to Duluth & Dollars Corner, "Carson (West)" to North Bonneville &
  Skamania); 55 flagged for a local check (Aloha's road qualifiers and the east Vancouver names are weakest).

**Install** (`install60.sh`: `prep60.py`, `release30.py` with `GEO_VERSION=3.29 PILOT_OUT=out60r`, release, units,
pops, `check_metros.py`; the repair moved nothing). 444 tracts changed piece; frozen as pieces release 3.29. Result: 150
sub-metros, 685 districts (682 outside Puerto Rico), 2,221 sub-districts, 13,681 community areas, 3,638 atlas units
(3,560 outside Puerto Rico: 2,960 counties whole and 184 counties as 600 pieces).

**Downstream** as in 3.28 (`OLD_RELEASE=3.28 NEW_RELEASE=3.29`, old units in `regions/pilot/base328/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (11 re-cut units); indicator checks passed; community-area shapes, parents and names changed only in Portland (81 areas); list places moved only into Portland's new or changed sub-districts (Providence Portland Medical Center to Central Northeast); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v465-v471 (seven parts, the viewer code last), 2026-12-28.

## Geography release 3.28 (2026-12-28): the San Antonio review

Source: the metro-by-metro review of San Antonio-New Braunfels, TX (`regions/pilot/sat_review/`: diagnostics, draft
builder, naming pass, review page https://claude.ai/artifact/WwRw8atM44uSgRXfp4B1nm). The owner asked for all six
first-pass proposals to be drafted and saved the verdict "draft, all names". Edits in
`regions/pilot/out59/edits/a_sanantonio.csv` (`sat_review/to_edits.py`), checked and applied by `fix59.py` (137 edits,
0 errors, 1 new problem: Medina, Atascosa & Wilson just under the review checker's 200k by residents plus a third of
jobs, 214k residents, above the installer's 100k, as drafted).

**What changed**
- **Sub-metros (3, was 2):** Central San Antonio & the South (1.04M: Downtown, Westside & Southeast; Southwest Side,
  Lackland & Macdona; Medina, Atascosa & Wilson), North & West San Antonio (1.22M) and Northeast & Hill Country
  (`41700-S06`, 557k), in place of North San Antonio & New Braunfels (1.52M, compactness 0.21, vote spread 26.0), which
  held the southwest ring, and Central & West San Antonio (1.29M). The rural south stays with the city's south side
  (with the northeast it would ring the city).
- **Districts (8, was 7):** Northeast Bexar, Guadalupe & Wilson (474k, vote spread 27.1) split into Kirby, Converse &
  Universal City (243k) and New Braunfels, Seguin & Schertz (`41700-D27`, 293k); Southwest Bexar, Medina & Atascosa
  (27.5) re-cut: Macdona and southwest Bexar to Southwest Side, Lackland & Macdona (399k), Medina, Atascosa & Wilson
  (214k, with Sandy Oaks) rural; Alamo Heights & Fort Sam Houston to San Antonio: North Side & Alamo Heights (489k);
  Timberwood Park and far north Bexar to Boerne, Bulverde & Timberwood Park (264k). Average vote spread inside districts
  16.4 to 13.5; largest district 535k to 489k.
- **Sub-districts (24, was 22):** Downtown, Eastside & Westside (125k) apart from Near North & North Central (138k);
  Westside & Southwest Side (160k) apart from Lackland, Port San Antonio & Far West (105k); Sandy Oaks to Atascosa County
  & Sandy Oaks. Largest sub-district 265k to 188k.
- **Names:** 111 community names replaced, of 113 briefed (three naming agents: north Bexar, south Bexar, the outer
  counties): planning-area labels and compass suffixes replaced with neighbourhoods (Prospect Hill, Woodlawn Lake &
  Beacon Hill, Oak Park-Northwood, Camelot, Longhorn (Toyota Field)) and towns (La Vernia, Castroville & Rio Medina);
  "Grass Pond Colony", a historic settlement, dropped from Wilson County's names; 72 flagged for a local check (the
  Southeast Side, the Far West and Potranco pockets and the Cibolo split are weakest).

**Install** (`install59.sh`: `prep59.py`, `release30.py` with `GEO_VERSION=3.28 PILOT_OUT=out59r`, release, units,
pops, `check_metros.py`, all ok; the repair moved nothing). 339 tracts changed piece; frozen as pieces release 3.28.
Result: 149 sub-metros, 682 districts (679 outside Puerto Rico), 2,219 sub-districts, 13,681 community areas, 3,635
atlas units (3,557 outside Puerto Rico: 2,962 counties whole and 182 counties as 595 pieces).

**Downstream** as in 3.27 (`OLD_RELEASE=3.27 NEW_RELEASE=3.28`, old units in `regions/pilot/base327/`; the CSA files
rebuilt too).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (15 re-cut units); indicator checks passed; community-area shapes, parents and names changed only in San Antonio (112 areas); list places moved only into San Antonio's new or changed sub-districts (San Antonio Refinery to Near North & North Central; Port San Antonio's airport (SKF) and the Center for Nuclear Waste Regulatory Analyses to Lackland, Port San Antonio & Far West); all 33 app checks and all 78 page tests at 1440 and 390 px passed. Published as atlas v458-v464 (seven parts, the viewer code last), 2026-12-28.

## Geography release 3.27 (2026-12-27): the Charlotte review

Source: the metro-by-metro review of Charlotte-Concord-Gastonia, NC-SC (`regions/pilot/clt_review/`: diagnostics, draft
builder, naming pass, review page https://claude.ai/artifact/Ttg1Uaky9Qq7gHdvYG8cC5). The owner asked for all six
first-pass proposals to be drafted and saved the verdict "draft, all names". Edits in
`regions/pilot/out58/edits/a_charlotte.csv` (`clt_review/to_edits.py`), checked and applied by `fix58.py` (154 edits,
0 errors, 2 new problems: Rowan County at 151k and Huntersville, Cornelius & Davidson at 123k by the checker's count,
under the review checker's 200k and above the installer's 100k, as drafted).

**What changed**
- **Sub-metros (4, was 3):** Gaston, Lincoln & Iredell (`16740-S10`, 557k, vote spread 19.2) and Cabarrus, Rowan & Union
  (694k, 21.8), in place of Cabarrus, Iredell, Gaston & Union (1.25M, compactness 0.18), a ring round Mecklenburg on the
  North Carolina side; Charlotte & Mecklenburg (1.23M) and York & Lancaster (454k) unchanged in extent.
- **Districts (12, was 7):** Mecklenburg in five (Uptown & East Charlotte 305k; South Charlotte, Matthews & Mint Hill
  302k; North Charlotte & University City 267k; West Charlotte & Steele Creek 235k; Huntersville, Cornelius & Davidson
  124k) in place of two of 608k and 626k; York & Lancaster in two (Rock Hill, Fort Mill & Indian Land; York, Chester &
  Lancaster) in place of one; Iredell County apart from Rowan County. Average vote spread inside districts 20.4 to 14.7;
  largest district 626k to 345k.
- **Sub-districts (27, was 24):** Croft (Highland Creek), South Middle (North) and Cedar Brook moved to the Mecklenburg
  sub-districts they sit in; West Gaston apart from Mount Holly, Belmont & Dallas; Salisbury & Spencer apart from South
  Rowan; Indian Trail & Stallings apart from Wingate, Unionville & Anson County; Indian Land joined to Fort Mill & Tega
  Cay. Average vote spread 12.6 to 10.9.
- **Names:** 124 community names replaced, of 126 briefed (three naming agents: Mecklenburg; the other North Carolina
  counties; the South Carolina counties): Charlotte's planning-ring labels ("South Middle (Northwest, Southwest)" and the
  like) replaced with neighbourhood names, compass suffixes, doubled lists and crossroads names (Reepsville, Goodsonville,
  Olin, Roughedge) replaced with towns; 84 flagged for a local check (Rock Hill has no official neighbourhood map; several
  Iredell and Union lines are low confidence).

**Install** (`install58.sh`: `prep58.py`, `release30.py` with `GEO_VERSION=3.27 PILOT_OUT=out58r`, release, units,
pops, `check_metros.py`, all ok; the repair moved nothing). 382 tracts changed piece; frozen as pieces release 3.27.
Result: 148 sub-metros, 681 districts (678 outside Puerto Rico), 2,217 sub-districts, 13,681 community areas, 3,634
atlas units (3,556 outside Puerto Rico: 2,962 counties whole and 182 counties as 594 pieces).

**Downstream** as in 3.26 (`OLD_RELEASE=3.26 NEW_RELEASE=3.27`, old units in `regions/pilot/base326/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (9 re-cut units); indicator checks passed; community-area shapes, parents and names changed only in Charlotte (130 areas); list places moved only into Charlotte's new or changed sub-districts (Novant Health Rowan Medical Center, the Salisbury research foundation, Rowan County Airport and the Buck and Rowan power plants to Salisbury & Spencer; Charlotte-Monroe Executive Airport to Indian Trail & Stallings; Sterling Capital Management to South Side & Pineville; MUSC Health Lancaster Medical Center placed in Lancaster); all 33 app checks and all 72 page tests at 1440 and 390 px passed. Published as atlas v448-v454 (seven parts, the viewer code last), 2026-12-27.

## Geography release 3.26 (2026-12-27): the St. Louis review

Source: the metro-by-metro review of St. Louis, MO-IL (`regions/pilot/stl_review/`: diagnostics, draft builder, naming
pass, review page https://claude.ai/artifact/SpJtgM7BMpNAZTSoHpfdvh). The owner asked for all six first-pass proposals
to be drafted and saved the verdict "draft, all names". Edits in `regions/pilot/out57/edits/a_stlouis.csv`
(`stl_review/to_edits.py`), checked and applied by `fix57.py` (104 edits, 0 errors, 3 new problems: O'Fallon, Mascoutah
& Monroe County at 130k, Belleville & East St. Louis at 144k and South County at 163k by the checker's count, under the
review checker's 200k and above the installer's 100k, as drafted).

**What changed**
- **Sub-metros (5, was 4):** St. Louis City & North County (654k, vote spread 20.6), Central & West County (452k, 25.7),
  South County, Jefferson & Franklin (`41180-S09`, 504k, 20.3), St. Charles, Lincoln & Warren (532k, 17.8) and Metro
  East (672k, unchanged), in place of St. Charles & Jefferson (873k, compactness 0.29), which joined two counties on
  opposite sides of St. Louis County, linked only through Franklin.
- **Districts (11, was 8):** St. Louis County in four (North County 376k, Central County 222k, West County 229k, South
  County 163k) in place of North County & University City, West County and South County; St. Charles in two (St.
  Charles, St. Peters & Harvester; O'Fallon, Wentzville, Lincoln & Warren); St. Clair & Monroe (286k, 31.0) in two
  (Belleville & East St. Louis; O'Fallon, Mascoutah & Monroe County). Average vote spread inside districts 19.1 to 16.4.
- **Sub-districts (31, was 28):** St. Louis City in three (North Side; Downtown, Central West End & Shaw; South City);
  Ferguson, Jennings & Normandy apart from Maryland Heights, Bridgeton & Overland (St. Ann and Overland moved); Jefferson
  County in two (Arnold, Imperial & High Ridge; Festus, Hillsboro & De Soto); Highland, Troy and Marine with Clinton &
  Bond; South County in two (Affton, Lemay & Mehlville; Oakville, Sappington & Concord). Average vote spread 10.7 to 8.4;
  largest sub-district 233k to 143k.
- **Names:** 70 community names replaced: 68 of the 77 briefed compass-style, doubled or small-village names (two naming
  agents: St. Louis City & County; the outer Missouri counties and Illinois) and two by hand from the first agent's
  census-block check (`naming/names_manual.csv`: Glendale & Rock Hill for "Maplewood & Rock Hill", Webster Groves for
  "Webster Groves & Glendale"); 47 flagged for a local check. Misplaced labels corrected: Lincoln County's "Troy" (Moscow
  Mills & Old Monroe; Troy was in "Troy (North)"), "Jarvis" (Hillsboro), "Victoria (West)" (De Soto), "Concord &
  Sappington" (Concord), "Northeast Chesterfield & West Creve Coeur" (all Chesterfield), "Jeff Vanderlou & Greater Ville
  (East)" (Old North St. Louis & Hyde Park). Left open: "Fenton" holds little of Fenton city; Winfield may lie in "Troy"
  rather than "Winfield & Elsberry"; Centreville (now part of Cahokia Heights) drafted as "Centreville & Signal Hill".

**Install** (`install57.sh`: `prep57.py`, `release30.py` with `GEO_VERSION=3.26 PILOT_OUT=out57r`, release, units,
pops, `check_metros.py`, all ok; the repair moved nothing). 389 tracts changed piece; frozen as pieces release 3.26.
Result: 147 sub-metros, 676 districts (673 outside Puerto Rico), 2,214 sub-districts, 13,681 community areas, 3,629
atlas units (3,551 outside Puerto Rico: 2,964 counties whole and 180 counties as 587 pieces).

**Downstream** as in 3.25 (`OLD_RELEASE=3.25 NEW_RELEASE=3.26`, old units in `regions/pilot/base325/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (8 re-cut units); indicator checks passed; community-area shapes, parents and names changed only in St. Louis (82 areas); list places moved only into St. Louis's new sub-districts (Barnes-Jewish, St. Louis Children's and SLU hospitals, Stifel, Wells Fargo Advisors, Stupp Bros and the Gateway Arch to Downtown, Central West End & Shaw; Ulysses S. Grant NHS and a port share to Affton, Lemay & Mehlville; Mercy Hospital Jefferson and a port share in Festus, Hillsboro & De Soto); all 33 app checks and all 72 page tests at 1440 and 390 px passed. Published as atlas v441-v447 (seven parts, the viewer code last), 2026-12-27.

## Geography release 3.25 (2026-12-26): the Orlando review

Source: the metro-by-metro review of Orlando-Kissimmee-Sanford (`regions/pilot/orl_review/`: diagnostics, draft builder,
naming pass, review page https://claude.ai/artifact/4xwLxMVCe9v9L9mtuwGfr4). The owner asked for all six first-pass
proposals to be drafted and saved the verdict "draft, all names". Edits in `regions/pilot/out56/edits/a_orlando.csv`
(`orl_review/to_edits.py`), checked and applied by `fix56.py` (117 edits, 0 errors, 3 new problems: Apopka, Ocoee &
Winter Garden at 199k, East Seminole at 189k and St. Cloud & East Osceola at 158k by the checker's count, under the
review checker's 200k and above the installer's 100k, as drafted).

**What changed**
- **Sub-metros (5, was 3):** Orlando & West Orange (915k, vote spread 21.5), East & South Orange (`36740-S08`, 621k),
  Osceola County (`36740-S09`, 473k), Seminole County (492k) and Lake County (456k), in place of Orange County (2.01M,
  19.4, which also held Osceola).
- **Districts (12, was 6):** Orange County in six (Downtown Orlando, Winter Park & Conway; West Orlando & Pine Hills;
  Apopka, Ocoee & Winter Garden; Horizon West, Dr. Phillips & Hunters Creek; Lake Nona, Meadow Woods & Pine Castle; East
  Orange & UCF) in place of three of 373-600k, including West Orange, Apopka & Winter Park, which paired Winter Park with
  the far west side; Lake, Seminole and Osceola in two each. Average vote spread inside districts 15.8 to 11.4; largest
  district 600k to 373k.
- **Sub-districts (22, was 21):** Pine Hills apart from Apopka, Ocoee & Tangerine; Randal Park, 15 km from downtown,
  moved to Meadow Woods, Lake Nona & Southchase.
- **Names:** 97 community names replaced: 92 of the 94 briefed compass-style or qualified names (two naming agents:
  Orange & Osceola; Seminole & Lake) and five by hand from their findings (`naming/names_manual.csv`: Rock Springs &
  Errol Estate for "Mount Plymouth Lakes", Sorrento for "Mount Plymouth & South Tavares", Altoona & Paisley for "Lake
  Kathryn", Windermere for "Ocoee, Bay Hill & Windermere", MetroWest); 77 flagged for a local check (page fetches were
  blocked). Misplaced labels corrected: "Orlando (North)" (Winter Park Pines & Lakemont, outside Orlando), "Orlando
  (South)" (Baldwin Park), the "Wadeview Park & Audubon Park" pair, downtown Kissimmee in "Southwest Kissimmee
  (Southeast)", and the "Dalhousie Acres" areas (Umatilla, Grand Island).

**Install** (`install56.sh`: `prep56.py`, `release30.py` with `GEO_VERSION=3.25 PILOT_OUT=out56r`, release, units,
pops, `check_metros.py`, all ok; the repair moved nothing). 425 tracts changed piece; frozen as pieces release 3.25.
Result: 146 sub-metros, 673 districts (670 outside Puerto Rico), 2,211 sub-districts, 13,681 community areas, 3,626
atlas units (3,548 outside Puerto Rico: 2,966 counties whole and 178 counties as 582 pieces).

**Downstream** as in 3.24 (`OLD_RELEASE=3.24 NEW_RELEASE=3.25`, old units in `regions/pilot/base324/`).

Checks: job, pay and GDP sum checks failed 0 (the first downstream run stopped on a dropped LODES 7 download before changing anything and was rerun); pillar totals unchanged (11 re-cut units); indicator checks passed; community-area shapes, parents and names changed only in Orlando, and no list places moved; all 33 app checks and all 72 page tests at 1440 and 390 px passed. Published as atlas v434-v440 (seven parts, the viewer code last), 2026-12-27.

## Geography release 3.24 (2026-12-26): the Baltimore review

Source: the metro-by-metro review of Baltimore-Columbia-Towson (`regions/pilot/bal_review/`: diagnostics, draft builder,
naming pass, review page https://claude.ai/artifact/RywfoXb4hR5DjdGsmZ8wdZ), the first full review of Baltimore (3.5
only split its floors). The owner asked for all six first-pass proposals to be drafted and saved the verdict "draft,
all names". Edits in `regions/pilot/out55/edits/a_baltimore.csv` (`bal_review/to_edits.py`), checked and applied by
`fix55.py` (105 edits, 0 errors, 1 new problem: Carroll County as its own district, 169k by the checker's count, under
the review checker's 200k and above the installer's 100k).

**What changed**
- **Sub-metros (5, was 3):** Baltimore City (570k), West & Central Baltimore County (`12580-S06`, 498k), Eastern
  Baltimore County & Harford (616k), Anne Arundel & Queen Anne's (658k) and Howard & Carroll (`12580-S07`, 516k), in place
  of Anne Arundel, Howard & Carroll (1.17M, vote spread 30.3) and Baltimore County & Harford (1.11M, 34.9).
- **Districts (10, was 6):** Baltimore: West & North and Baltimore: Downtown & East in place of one city district
  (570k); Howard County and Carroll County in place of Howard & Carroll (516k, 35.2); Glen Burnie, Odenton & Severn and
  Annapolis, Severna Park & Queen Anne's in place of Anne Arundel & Queen Anne's (658k); Catonsville, Randallstown &
  Pikesville and Towson, Timonium & Reisterstown in place of Baltimore County (498k). Average vote spread inside
  districts 26.1 to 21.1; largest district 658k to 360k.
- **Sub-districts (28, was 24):** Baltimore City as Downtown, Fells Point & Canton; Southwest & South; North; Northeast
  & East; and Northwest (unchanged); Catonsville & Arbutus, with Woodlawn joining Randallstown & Milford Mill; Pikesville,
  Owings Mills & Garrison and Reisterstown & Northern Baltimore County; Annapolis & Parole and Edgewater, Riva & South
  County.
- **Names:** 76 community names replaced: 73 of the 74 briefed compass-style or qualified names (two naming agents:
  Baltimore City & County; Anne Arundel, Howard, Carroll & Harford) and three by hand from their findings ("Severna Park
  & Odenton" is Crownsville & Herald Harbor; "Kingsville" is Jacksonville & Glen Arm, and the real Kingsville lies in
  "Honeygo", now Honeygo & Kingsville); 29 flagged for a local check. The agents could reach the city's and county's
  neighbourhood map services this time. Misplaced labels corrected: the "Downtown & Seton Hill" parts (Pigtown & Carroll
  Park, Locust Point & Riverside; Seton Hill lies in none of them), the "Allendale, Irvington & S. Hilton" parts (Ten
  Hills & Beechfield, Morrell Park & Violetville), "Marbeth Hill (Northwest)" (Silver Run & Union Bridge), "Shady Side &
  Deale (West)" (Tracys Landing & Friendship) and "West Towson (West)" (Ruxton & Riderwood); Columbia's areas carry
  their village names.

**Install** (`install55.sh`: `prep55.py`, `release30.py` with `GEO_VERSION=3.24 PILOT_OUT=out55r`, release, units,
pops, `check_metros.py`, all ok; the repair moved nothing). 456 tracts changed piece; frozen as pieces release 3.24.
Result: 144 sub-metros, 667 districts (664 outside Puerto Rico), 2,210 sub-districts, 13,681 community areas, 3,620
atlas units (3,542 outside Puerto Rico: 2,968 counties whole and 176 counties as 574 pieces).

**Downstream** as in 3.23 (`OLD_RELEASE=3.23 NEW_RELEASE=3.24`, old units in `regions/pilot/base323/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (6 re-cut units); indicator checks passed; community-area shapes, parents and names changed only in Baltimore; four list places moved, all inside Baltimore into the new sub-districts (MedStar Harbor and Saint Agnes hospitals to Baltimore: Southwest & South, MedStar Union Memorial to Baltimore: North, Annapolis Lee Airport to Edgewater, Riva & South County); all 33 app checks and all 72 page tests at 1440 and 390 px passed. Published as atlas v427-v433 (seven parts, the viewer code last), 2026-12-26.

## Geography release 3.23 (2026-12-26): the Denver review

Source: the metro-by-metro review of Denver-Aurora-Centennial (`regions/pilot/den_review/`: diagnostics, draft builder,
naming pass, review page https://claude.ai/artifact/LH1FM2qyjXmzY8AnPxsS9v). The owner asked for all six first-pass
proposals to be drafted and saved the verdict "draft, all names" with the note "South Metro sub-metro rename"; asked for
the name, the owner chose "South Suburbs & Plains". Drafting moved Tower Triangle (East), north of Aurora by the airport,
to Tower Triangle (West), and South Table Mountain Park next to Golden, so neither is cut off. Edits in
`regions/pilot/out54/edits/a_denver.csv` (`den_review/to_edits.py`), checked and applied by `fix54.py` (144 edits, 0
errors, 1 new problem: Northeast Denver at 192k, under the review checker's 200k and above the installer's 100k, as the
draft said).

**What changed**
- **Sub-metros (5, was 2):** Denver (748k, vote spread 14.8), North Metro (`19740-S03`, 555k), West Metro (`19740-S04`,
  614k), Aurora & Southeast Metro (`19740-S05`, 587k) and South Suburbs & Plains (589k: Littleton, Englewood, Highlands
  Ranch, Lone Tree, Parker, Castle Rock, Elbert County), in place of Denver, North & West Metro (1.93M, 23.9) and South
  Metro Denver (1.16M, 21.2).
- **Districts (11, was 6):** Central, Northeast and South Denver in place of two city districts (compactness 0.16 and
  0.12); Westminster, Broomfield & Northglenn; Thornton, Commerce City & Brighton; Arvada, Wheat Ridge & Golden; Lakewood
  & the Foothills; North & Central Aurora; Centennial & Southeast Aurora; Littleton, Highlands Ranch & Lone Tree; Parker,
  Castle Rock & Elbert County, in place of four suburban districts of 529-628k. Average vote spread inside districts 15.8
  to 11.3.
- **Sub-districts (25, was 21):** Elbert County & the Eastern Plains (Elizabeth, Kiowa, Byers, Deer Trail, Manila) apart
  from Southeast Aurora; Evergreen, Conifer & the Mountains with Golden moved to Wheat Ridge, Golden & North Lakewood;
  Westminster, Federal Heights & Northglenn and Thornton; Commerce City, Welby & Berkley and Brighton & Northeast Commerce
  City. Average vote spread inside sub-districts 9.5 to 7.5.
- **Names:** 113 of the 116 compass-style or qualified community names replaced by two naming agents (Denver, Adams &
  Jefferson; Arapahoe, Douglas & Elbert); 87 flagged for a local check. Aurora's names follow the city's official
  neighbourhood file. One clash fixed by hand ("Painted Prairie (Tower Road)" beside Aurora's official Aurora
  Highlands). Misplaced labels corrected: "Traditions & Tollgate Crossing (East)" (Byers & Deer Trail), the three
  "Kiowa" areas, "East Littleton" (Downtown Littleton), "Far East Arapahoe" (Copperleaf & Saddle Rock Ridge), "North
  Lakewood & Southeast Golden" (Applewood) and "Harvey Park & Harvey Park South (East)" (College View & Overland).

**Install** (`install54.sh`: `prep54.py`, `release30.py` with `GEO_VERSION=3.23 PILOT_OUT=out54r`, release, units,
pops, `check_metros.py`, all ok; the repair moved nothing). 654 tracts changed piece; frozen as pieces release 3.23.
Result: 142 sub-metros, 663 districts (660 outside Puerto Rico), 2,206 sub-districts, 13,681 community areas, 3,617
atlas units (3,539 outside Puerto Rico: 2,970 counties whole and 174 counties as 569 pieces).

**Downstream** as in 3.22 (`OLD_RELEASE=3.22 NEW_RELEASE=3.23`, old units in `regions/pilot/base322/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (16 re-cut units); indicator checks passed; community-area shapes, parents and names changed only in Denver; two list places moved, both inside Denver into Wheat Ridge, Golden & North Lakewood (Intermountain Health Lutheran Hospital, the National Renewable Energy Laboratory); all 33 app checks and all 72 page tests at 1440 and 390 px passed. Published as atlas v420-v426 (seven parts, the viewer code last), 2026-12-26.

## Geography release 3.22 (2026-12-25): the Tampa review

Source: the metro-by-metro review of Tampa-St. Petersburg (`regions/pilot/tpa_review/`: diagnostics, draft builder,
naming pass, review page https://claude.ai/artifact/HuPQCZCV85mkqQax1WqEhU). The owner asked for all six first-pass
proposals to be drafted and saved the verdict "draft, all names". One first-pass idea changed in drafting: Dunedin does
not touch Safety Harbor (Clearwater lies between), so Dunedin stays with Palm Harbor and Tarpon Springs and East Lake,
Oldsmar & Safety Harbor became its own sub-district. Edits in `regions/pilot/out53/edits/a_tampa.csv`
(`tpa_review/to_edits.py`), checked and applied by `fix53.py` (136 edits, 0 errors, 0 new problems).

**What changed**
- **Sub-metros (4, was 2):** Tampa & North Hillsborough (`45300-S06`, 892k, vote spread 22.5), South & East
  Hillsborough (`45300-S07`, 665k, 19.0) and Pasco & Hernando (913k, 11.5) in place of Hillsborough, Pasco & Hernando
  (2.47M, 23.5); Pinellas (949k) unchanged.
- **Districts (12, was 9):** Tampa (291k: South Tampa, downtown, Ybor, West Tampa, Seminole Heights), USF, Temple
  Terrace & New Tampa (242k) and Northwest Hillsborough (359k) in place of Tampa (406k, three pieces, compactness 0.10)
  and Northwest Hillsborough (416k); East Hillsborough (398k: Brandon, Valrico, FishHawk, Seffner, Plant City) and
  Riverview & the South Shore (267k) in place of Brandon, Riverview & South Shore (531k) and East Hillsborough (205k,
  vote spread 30.8); West, Central and East Pasco (228-233k) in place of Pasco County (691k). Average vote spread inside
  districts 14.9 to 12.4.
- **Sub-districts (31, was 26):** Temple Terrace, USF & East Lake out of Plant City, Seffner & Thonotosassa; Tampa as
  Downtown, Ybor & East Tampa and Seminole Heights & West Tampa, with North Tampa joining the University Area;
  St. Petersburg as Downtown & South, West, Gulfport & the Beaches, and North & Northeast; East Lake, Oldsmar & Safety
  Harbor out of Palm Harbor, Dunedin & Tarpon Springs; Zephyrhills & Dade City, Connerton & East Land O' Lakes, and
  North Wesley Chapel with Wesley Chapel & Pebble Creek. Largest sub-district 232k to 168k.
- **Names:** 102 of the 104 compass-style or qualified community names replaced by two naming agents (Hillsborough;
  Pinellas, Pasco & Hernando); 88 flagged for a local check (page fetches were blocked, so boundaries were placed from
  search snippets, points and bounding boxes). Misplaced labels corrected: the two "Downtown River Arts" areas (Ybor
  City & Channel District; Downtown Tampa & Tampa Heights), "University of Tampa (West)" (Westshore & Bon Air), the "Old
  Seminole Heights" pair, "Far North Pinellas" (Greenbriar) and several St. Petersburg compass labels (Midtown, Kenwood
  & Woodlawn, Pinellas Point, Childs Park).

**Install** (`install53.sh`: `prep53.py`, `release30.py` with `GEO_VERSION=3.22 PILOT_OUT=out53r`, release, units,
pops, `check_metros.py`, all ok; the repair moved nothing). 463 tracts changed piece; frozen as pieces release 3.22.
Result: 139 sub-metros, 658 districts (655 outside Puerto Rico), 2,202 sub-districts, 13,681 community areas, 3,609
atlas units (3,531 outside Puerto Rico: 2,972 counties whole and 172 counties as 559 pieces; Hillsborough is now split
between two sub-metros).

**Downstream** as in 3.21 (`OLD_RELEASE=3.21 NEW_RELEASE=3.22`, old units in `regions/pilot/base321/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (8 re-cut units); indicator checks passed; community-area shapes, parents and names changed only in Tampa; six list places moved, all inside Tampa into the new sub-districts (Busch Gardens to University Area & North Tampa, the Tampa port's half and DoubleLine to Downtown, Ybor & East Tampa, Mease Countryside Hospital to East Lake, Oldsmar & Safety Harbor, St. Anthony's to St. Petersburg: Downtown & South, HCA Florida St. Petersburg to West, Gulfport & the Beaches); all 33 app checks and all 72 page tests at 1440 and 390 px passed. Published as atlas v413-v419 (seven parts, the viewer code last), 2026-12-25.

## Geography release 3.21 (2026-12-25): the San Diego review

Source: the metro-by-metro review of San Diego (`regions/pilot/sdg_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/R82aWAGiVbiddBiCH1WXGs). The owner asked for all six first-pass proposals to be
drafted and saved the verdict "draft, all names". The first install failed the name check (district and sub-metro
both "Northern San Diego") and its repair moved National City into the Chula Vista district (National City does not
touch Otay Mesa, San Ysidro & Imperial Beach); it was removed before anything downstream, the district renamed and the
South Bay split made explicit, and the owner kept two South Bay districts with the small southern one (161k, under
the review checker's 200k, above the installer's 100k). Edits in `regions/pilot/out52/edits/a_sandiego.csv`
(`sdg_review/to_edits.py`), checked and applied by `fix52.py` (179 edits, 0 errors, 1 new problem: that small district).

**What changed**
- **Sub-metros (5, was 2):** Central San Diego (501k: Downtown, Mid-City & Southeast), Northern San Diego (`41740-S07`,
  827k), South Bay (`41740-S08`, 499k), East County (`41740-S09`, 531k) and North County (924k), in place of Central,
  South Bay & East County (2.19M, vote spread 23.7) and North County (1.09M).
- **Districts (9, was 6):** San Diego: Coast & Clairemont (377k) and San Diego: Mira Mesa & Rancho Bernardo (450k, with
  Navajo & Tierrasanta, Scripps Ranch and Black Mountain Ranch from North County) in place of San Diego: Coast, Mira
  Mesa & Clairemont (663k); North County Coastal (459k) and North County Inland (465k); La Mesa, El Cajon & Spring Valley
  (290k) and Santee, Lakeside & the Backcountry (241k) in place of East County (531k, 21.3); Chula Vista & National City
  (338k) and Otay Mesa, San Ysidro & Imperial Beach (161k, with Coronado). Average vote spread inside districts 12.5 to
  10.5.
- **Sub-districts:** Chula Vista as Downtown, Castle Park & Otay and Eastlake & Otay Ranch; Downtown, Uptown & North Park
  as Downtown & Uptown and North Park & Logan Heights; Jamul and Rancho San Diego with the backcountry; Clairemont Mesa
  with Linda Vista & Clairemont; Black Mountain Ranch with Rancho Bernardo & Scripps Ranch.
- **Names:** all 144 compass-style or qualified community names replaced by two naming agents (the city of San Diego
  and the rest of the county); 83 flagged for a local check (web pages were mostly blocked). Misplaced labels
  corrected (the four downtown parts, Rancho del Rey for "Sunnyside", Rolling Hills Ranch for "Eastlake Greens").

**Install** (`install52.sh`: `prep52.py`, `release30.py` with `GEO_VERSION=3.21 PILOT_OUT=out52r`, release, units,
pops, `check_metros.py`, all ok; the repair moved nothing). 614 tracts changed piece; frozen as pieces release 3.21.
Result: 137 sub-metros, 655 districts (652 outside Puerto Rico), 2,197 sub-districts, 13,681 community areas, 3,606
atlas units (3,528 outside Puerto Rico: 2,973 counties whole and 171 counties as 555 pieces).

**Downstream** as in 3.20 (`OLD_RELEASE=3.20 NEW_RELEASE=3.21`, old units in `regions/pilot/base320/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (8 re-cut units); indicator checks passed; map files changed only in San Diego, and no list places moved; all 33 app checks and all 72 page tests at 1440 and 390 px passed. Published as atlas v404-v409 (six parts, the viewer code last), 2026-12-25.

## Geography release 3.20 (2026-12-25): the Minneapolis-St. Paul review

Source: the metro-by-metro review of Minneapolis-St. Paul (`regions/pilot/msp_review/`: diagnostics, draft builder,
naming pass, review page https://claude.ai/artifact/KhVVWiM8Kha8uzLTbjSwvk). The owner asked for all six first-pass
proposals to be drafted and saved the verdict "draft, all names", then reworked the suburbs around Minneapolis through
eight layouts on the page (Golden Valley and Brooklyn Center "seem to have more in common with St. Louis Park than with
Maple Grove") and chose layout H, with Plymouth kept whole: Maple Grove, Otsego & Lake Minnetonka has 259,899
residents, 101 under the review's 260k target for a metro of this size; the installer's floor is 100k. Edits in
`regions/pilot/out51/edits/a_minneapolis.csv` (`msp_review/to_edits.py`, `build.variant('outerbp2')`), checked and
applied by `fix51.py` (122 edits, 0 errors, 0 new problems).

**What changed**
- **Sub-metros (5, was 2):** Minneapolis & Inner Ring (793k, vote spread 16.4), West Metro (`33460-S09`, 849k),
  Anoka & the Northern Exurbs (`33460-S10`, 666k), St. Paul & Ramsey County (596k) and Dakota, Washington & St. Croix
  (`33460-S11`, 886k), in place of Minneapolis & West Metro (2.36M, 37.7) and St. Paul & East Metro (1.43M, 25.4).
- **Districts (11, was 10):** Brooklyn Park, St. Louis Park & Edina (357k, 8.4: Brooklyn Park, Brooklyn Center,
  Crystal, New Hope, Robbinsdale, Golden Valley, St. Louis Park, Hopkins, Edina, Richfield); Bloomington, Eden Prairie
  & Plymouth (286k, 4.1, with Minnetonka); Maple Grove, Otsego & Lake Minnetonka (260k, with St. Michael, Albertville &
  Otsego from Wright County); Scott & Carver (303k), in place of Northwest Metro (456k, 23.9), Bloomington, Scott &
  Carver (392k, 23.1) and Edina, Plymouth & Eden Prairie; Fridley & Columbia Heights with suburban Ramsey as
  Roseville, Fridley & White Bear Lake (290k, was 235k). Average vote spread inside districts 15.9 to 12.7.
- **Sub-districts:** Minneapolis in five (North, Northeast & University, Downtown, Phillips & Powderhorn, Southwest,
  Longfellow & Nokomis) in place of two of 225k and 211k.
- **Names:** 87 of 95 compass-style or qualified community names replaced by two naming agents, plus six official
  names written with plain hyphens ("Hamline-Midway", "Summit-University", "Near North & Harrison"); 60 flagged for a
  local check. Minneapolis's follow its neighbourhoods, St. Paul's its planning districts; misplaced labels corrected
  (the merged "Downtown St. Paul & Frogtown" and "Union Park & Summit Hill" parts, Keewaydin and Northrop, the east side
  of St. Cloud).

**Install** (`install51.sh`: `prep51.py`, `release30.py` with `GEO_VERSION=3.20 PILOT_OUT=out51r`, release, units,
pops, `check_metros.py`, all ok; the repair moved nothing). 296 tracts changed piece; Anoka County is now split into
pieces (Fridley and Columbia Heights in the Ramsey sub-metro); frozen as pieces release 3.20. Result: 134 sub-metros,
652 districts (649 outside Puerto Rico), 2,195 sub-districts, 13,681 community areas, 3,603 atlas units (3,525 outside
Puerto Rico: 2,973 counties whole and 171 counties as 552 pieces).

**Downstream** as in 3.19 (`OLD_RELEASE=3.19 NEW_RELEASE=3.20`, old units in `regions/pilot/base319/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (5 re-cut units); indicator checks passed; map files changed only in Minneapolis-St. Paul, and the 13 list places that moved all stayed in Minneapolis (downtown firms and hospitals into Minneapolis: Downtown, Phillips & Powderhorn; the Mississippi recreation area's shares); all 33 app checks and all 72 page tests at 1440 and 390 px passed. Published as atlas v398-v403 (six parts, the viewer code last), 2026-12-25.

## Geography release 3.19 (2026-12-24): the Seattle review

Source: the metro-by-metro review of Seattle-Tacoma (`regions/pilot/sea_review/`: diagnostics, draft builder, naming
pass, review page https://claude.ai/artifact/And5syDPUqnp44BBd8PDdR). Seattle had only the floor splits of 3.5 before.
The owner asked for all five first-pass proposals to be drafted and saved the verdict "draft, all names", leaving
Vashon Island to Claude ("leaning Tacoma"). The draft had moved Vashon to West Seattle (King County, the main ferry,
a Seattle-like vote); kept with Tacoma, as today, because the atlas links Gig Harbor to the Tacoma district only across
the water gaps by Vashon and Maury Island (moved, the district checked as three pieces). Edits in
`regions/pilot/out50/edits/a_seattle.csv` (`sea_review/to_edits.py`), checked and applied by `fix50.py` (146 edits,
0 errors, 0 new problems).

**What changed**
- **Sub-metros (5, was 4), by county and city:** Eastside (`42660-S08`, 671k, vote spread 7.2) and Snohomish County
  (871k) in place of Eastside & Snohomish County (1.54M); Seattle (847k: the whole city with Shoreline); South King
  County (816k: Renton, Burien & SeaTac with Kent, Federal Way & Auburn) in place of South Seattle, Renton & Burien;
  Pierce County (957k) in place of Pierce County & South King (1.48M, eight pieces).
- **Districts (10):** Seattle & Shoreline (629k) and South Seattle & West Seattle (218k, under the floor, in another
  sub-metro) as North Seattle & Shoreline (412k) and Central, South & West Seattle (435k); Tacoma & Gig Harbor and
  Lakewood, Puyallup & Graham (vote spread 17.3) as Tacoma, Lakewood & Gig Harbor (469k) and Puyallup, Spanaway & East
  Pierce (488k, 13.3).
- **Sub-districts:** Seattle: University District & Northgate (238k) as University District & Ravenna (132k) and
  Northgate, Lake City & Bitter Lake (106k); West Seattle & Rainier Valley (218k) as West Seattle (102k) and Beacon
  Hill & Rainier Valley (116k).
- **Names:** 125 of 129 compass-style or qualified community names replaced by two naming agents, plus "Downtown
  Renton", which covers the Renton Highlands (now "Renton Highlands"; downtown is in "Renton City Center"); 66 flagged
  for a local check. Seattle's follow its Community Reporting Areas; misplaced labels corrected (the "Downtown Everett"
  areas in south Everett, Crossroads in "East Bellevue: Highlands", the "Leber" areas in rural south Pierce).

**Install** (`install50.sh`: `prep50.py`, `release30.py` with `GEO_VERSION=3.19 PILOT_OUT=out50r`, release, units,
pops, `check_metros.py`, all ok; the repair moved nothing). 382 tracts changed piece; frozen as pieces release 3.19.
Result: 131 sub-metros, 651 districts (648 outside Puerto Rico), 2,192 sub-districts, 13,681 community areas, 3,602
atlas units (3,524 outside Puerto Rico: 2,974 counties whole and 170 counties as 550 pieces).

**Downstream** as in 3.18 (`OLD_RELEASE=3.18 NEW_RELEASE=3.19`, old units in `regions/pilot/base318/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (4 re-cut units); indicator checks passed; map files changed only in Seattle-Tacoma, and of the list places only Boeing Field moved (to Seattle: Beacon Hill & Rainier Valley); all 33 app checks and all 72 page tests at 1440 and 390 px passed. Published as atlas v392-v397 (six parts, the viewer code last), 2026-12-24.

## Geography release 3.18 (2026-12-24): the Detroit review

Source: the metro-by-metro review of Detroit (`regions/pilot/det_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/WtKnTGtqPoBuXtxdxcB6z6). The owner asked for all six first-pass proposals to be
drafted and saved the verdict "draft, all names" with no area notes. Edits in `regions/pilot/out49/edits/a_detroit.csv`
(`det_review/to_edits.py`), checked and applied by `fix49.py` (129 edits, 0 errors, 0 new problems).

**What changed**
- **Sub-metros (5, was 4):** Wayne County (1.77M, vote spread 38.8) as Detroit & the Grosse Pointes (`19820-S11`, 739k,
  21.5) and Western & Downriver Wayne (`19820-S09`, 1.03M, 20.7).
- **Districts (11, was 9):** Downriver (396k: Taylor; Lincoln Park, Southgate & Allen Park; Brownstown, Trenton &
  Woodhaven; Van Buren, Romulus & Huron) apart from Dearborn, Westland & Inkster (322k), in place of one district of
  718k in three pieces; Southfield, Royal Oak & Birmingham (353k) and Troy, Rochester, Pontiac & Orion (414k) in place
  of Pontiac, Birmingham & Southfield (vote spread 35.3) and Royal Oak, Troy & Rochester Hills; South Macomb (575k, one
  district) as Warren & Sterling Heights (279k) and Clinton, St. Clair Shores & Roseville (296k). Average vote spread
  inside districts 19.1 to 18.2.
- **Sub-districts:** Detroit: Downtown, Midtown & Southwest (compactness 0.24) as Detroit: Downtown & Midtown (123k,
  vote spread 1.6) and Detroit: Southwest (63k, 3.0); Taylor (61k) apart from Westland, Dearborn Heights & Inkster.
- **Names:** 112 of 117 compass-style or qualified community names replaced by two naming agents, plus "Richmond", which
  covers Armada and Richmond townships (the city sits in another area); 90 flagged for a local check. Misplaced labels
  corrected (downtown Pontiac, the "Peters" parts in St. Clair County, Annapolis Park in Westland).

**Install** (`install49.sh`: `prep49.py`, `release30.py` with `GEO_VERSION=3.18 PILOT_OUT=out49r`, release, units,
pops, `check_metros.py`, all ok; the repair moved nothing). 629 tracts changed piece; frozen as pieces release 3.18.
Result: 130 sub-metros, 651 districts (648 outside Puerto Rico), 2,190 sub-districts, 13,681 community areas, 3,602
atlas units (3,524 outside Puerto Rico: 2,974 counties whole and 170 counties as 550 pieces).

**Downstream** as in 3.17 (`OLD_RELEASE=3.17 NEW_RELEASE=3.18`, old units in `regions/pilot/base317/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (6 re-cut units); indicator checks passed; map files changed only in Detroit, and of the list places only the Detroit-Wayne County port moved (to Detroit: Southwest); all 33 app checks and all 72 page tests at 1440 and 390 px passed. Published as atlas v386-v391 (six parts, the viewer code last), 2026-12-24.

## Geography release 3.17 (2026-12-24): the San Francisco review

Source: the metro-by-metro review of San Francisco-Oakland (`regions/pilot/sfo_review/`: diagnostics, draft builder,
naming pass, review page https://claude.ai/artifact/N7P1GNwp84t4h2RH8UAvoj). The owner asked for all six first-pass
proposals to be drafted and saved the verdict "draft, all names" with no area notes (the first save did not reach the
page's sheet, which had been opened before its database was declared; saved again after a reload). Edits in
`regions/pilot/out48/edits/a_sanfrancisco.csv` (`sfo_review/to_edits.py`), checked and applied by `fix48.py` (222
edits, 0 errors, 0 new problems).

**What changed**
- **Sub-metros (5, was 4):** San Francisco & Marin (1.08M) and the Peninsula (`41860-S08`, 743k: Daly City, South San
  Francisco & San Bruno; San Mateo, Burlingame & Pacifica; Redwood City & Menlo Park) in place of San Francisco,
  Peninsula & Marin (1.82M, compactness 0.14, four pieces).
- **Districts (14, was 13):** Oakland, Berkeley & Alameda (685k, one district) as Berkeley & North Oakland (362k) and
  East Oakland & Alameda (322k); Contra Costa as East Contra Costa (361k), Central Contra Costa (386k, with Martinez) and
  Richmond & El Cerrito, with San Ramon & Danville moving to the Tri-Valley (381k, in the Hayward, Fremont & Tri-Valley
  sub-metro); Hayward, San Leandro & Castro Valley (381k) and Fremont, Newark & Union City (338k) in place of Fremont,
  Hayward, Union City & Newark (502k) and San Leandro, San Lorenzo & Castro Valley (219k, under the floor).
- **Sub-districts:** San Francisco: Mission, Excelsior & Bayview (vote spread 20.6) as Mission, Castro & Noe Valley
  (5.4) and Excelsior & Bayview (9.3); Martinez with Concord & Pleasant Hill, leaving Pittsburg & Bay Point.
- **Names:** 200 of 203 compass-style or qualified community names replaced by three naming agents, plus "Elmwood &
  Claremont", which covers Downtown Berkeley and Southside (now "Downtown Berkeley & Southside"); 133 flagged for a
  local check. San Francisco's follow the city's neighbourhood map, Fremont's and Hayward's their official lists;
  misplaced labels corrected (the "Downtown Berkeley" and "Rockridge" parts, North Beach, Hayward's hills). Not
  changed: Treasure Island (City of San Francisco) sits in the Alameda sub-district.

**Install** (`install48.sh`: `prep48.py`, `release30.py` with `GEO_VERSION=3.17 PILOT_OUT=out48r`, release, units,
pops, `check_metros.py`, all ok). 517 tracts changed piece; frozen as pieces release 3.17. Result: 129 sub-metros,
649 districts (646 outside Puerto Rico), 2,188 sub-districts, 13,681 community areas, 3,600 atlas units (3,522
outside Puerto Rico: 2,974 counties whole and 170 counties as 548 pieces).

**Downstream** as in 3.16 (`OLD_RELEASE=3.16 NEW_RELEASE=3.17`, old units in `regions/pilot/base316/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (7 re-cut units); indicator checks passed; map files and list places changed only in San Francisco-Oakland; all 33 app checks and all 72 page tests at 1440 and 390 px passed. Published as atlas v380-v385 (six parts, the viewer code last), 2026-12-24.

## Geography release 3.16 (2026-12-23): the Riverside review

Source: the metro-by-metro review of Riverside-San Bernardino (`regions/pilot/rsd_review/`: diagnostics, draft builder,
naming pass, review page https://claude.ai/artifact/5Pf5aJPKY5ne3oK2rMUTcj). The owner asked for all five first-pass
proposals to be drafted and saved the verdict "draft, all names" with no area notes. Edits in
`regions/pilot/out47/edits/a_riverside.csv` (`rsd_review/to_edits.py`), checked and applied by `fix47.py` (229 edits,
0 errors, 0 new problems).

**What changed**
- **Sub-metros (6, was 2):** the two counties (2.55M and 2.22M) become six by valley: Western Riverside (1.08M: City of
  Riverside; Corona, Jurupa Valley & Eastvale; Moreno Valley & Perris), Southwest Riverside & San Jacinto Valley
  (`40140-S10`, 978k: Temecula & Murrieta; Lake Elsinore, Wildomar & Mead Valley; Hemet, San Jacinto, Menifee & the
  Pass), Coachella Valley (`S11`, 483k), West Valley (1.02M: Ontario, Rancho Cucamonga & Chino; Fontana & Rialto), East
  Valley (`S12`, 560k: San Bernardino & Highland; Redlands, Loma Linda, Yucaipa & Colton) and High Desert & Mountains
  (`S13`, 642k). `S01`-`S06` and `S09` are redrawn or retired in the registry.
- **Districts (12 as before, regrouped):** Moreno Valley & Perris (332k) and Hemet, San Jacinto, Menifee & the Pass
  (455k) in place of Moreno Valley, Hemet & Beaumont (576k, compactness 0.22) and Perris & Menifee (212k, two pieces);
  San Bernardino & Highland (296k; the City of San Bernardino district was 229k, under the floor), Redlands, Loma Linda,
  Yucaipa & Colton (263k; still mixed, vote spread 19.5) and Fontana & Rialto (349k).
- **Sub-districts:** Riverside: South & East (vote spread 20.9) as Riverside: Central & East and Riverside: Orangecrest &
  Mission Grove; Palm Springs & Cathedral City (18.9) without Desert Hot Springs & Rancho Mirage.
- **Names:** 204 of 211 compass-style or qualified community names replaced by three naming agents, plus "Serrano
  Heights", which covers Hidden Springs (now "Hidden Springs"); 154 flagged for a local check. Misplaced labels
  corrected (Ontario's downtown, Redlands' downtown, "Southeast Hemet & West La Quinta" as McSweeny Farms & Sage);
  Riverside's names follow the city's 2023 neighbourhood map; Jurupa Valley's its former CDPs.

**Install** (`install47.sh`: `prep47.py`, `release30.py` with `GEO_VERSION=3.16 PILOT_OUT=out47r`, release, units,
pops, `check_metros.py`, all ok). 334 tracts changed piece; frozen as pieces release 3.16. Result: 128 sub-metros,
648 districts (645 outside Puerto Rico), 2,187 sub-districts, 13,681 community areas, 3,598 atlas units.

**Downstream** as in 3.15 (`OLD_RELEASE=3.15 NEW_RELEASE=3.16`, old units in `regions/pilot/base315/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (5 re-cut units); indicator checks passed; map files and list places changed only in Riverside-San Bernardino; all 33 app checks and all 72 page tests at 1440 and 390 px passed. Published as atlas v374-v379 (six parts, the viewer code last), 2026-12-24.

## Geography release 3.15 (2026-12-23): the Boston review

Source: the metro-by-metro review of Boston (`regions/pilot/bos_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/MpBoWGpMS2A7ynruGyGw1L). The owner asked for all six first-pass proposals to be
drafted and saved the verdict "draft, all names" with no area notes. Edits in `regions/pilot/out46/edits/a_boston.csv`
(`bos_review/to_edits.py`) and `b_chelsea.csv`, checked and applied by `fix46.py` (190 edits, 0 errors, 0 new problems).

**What changed**
- **Districts (11, was 9):** Boston, Brookline & Chelsea (856k, compactness 0.12) in two: Central Boston & Brookline
  (391k: Downtown, Beacon Hill & South Boston, East Boston & Charlestown, Back Bay, Fenway & South End,
  Allston-Brighton, Brookline) and South & Southwest Boston (345k: Dorchester & Mattapan, Roxbury & Jamaica Plain, West
  Roxbury, Roslindale & Hyde Park); Cambridge, Somerville, Malden & Woburn (688k, vote spread 22.6) in two: Cambridge,
  Somerville & Arlington (377k) and North Suburbs: Malden, Revere & Woburn (429k, with Revere, Chelsea & Winthrop from
  the Boston district). Five sub-metros as before.
- **Sub-districts:** Dorchester, Roxbury & South Boston (261k) regrouped: Dorchester & Mattapan; Roxbury & Jamaica Plain
  (with Mission Hill; Jamaica Plain from West Roxbury, Roslindale & Hyde Park); South Boston with Downtown & Beacon Hill
  (alone it is 43k, under the 50k floor); East Boston & Charlestown its own. Milton & Randolph apart from Braintree,
  which joins Weymouth & Braintree (vote spread 21.3 -> 11.0 and 3.3). Dracut & Tyngsborough join Lowell (Lowell,
  Dracut & Tyngsborough; Westford, Groton & Pepperell): Westford's vote spread falls 15.3 -> 11.7, Lowell's rises
  8.5 -> 15.1.
- **Tract fix (`b_chelsea.csv`):** a Fort Point Channel tract with no residents (25025061202) had been assigned to the
  South Chelsea community area; once Chelsea left the Boston district it was a cut-off fragment, and the first install
  of 3.15 moved all of South Chelsea into downtown with it. The tract now belongs to South Boston, and 3.15 was
  reinstalled (it had not been published).
- **Names:** 168 of 172 compass-style or qualified community names replaced by three naming agents (98 flagged for a
  local check), plus "Downtown Lynn", which covers West Lynn and Pine Hill (now "West Lynn & Pine Hill"); misplaced
  labels corrected (Lynn's downtown, the two Londonderry areas, Andover in "North Andover", Campello, Framingham and
  Natick centres). Not changed: South Chelsea's outline takes in harbour water as far as South Boston.

**Install** (`install46.sh`: `prep46.py`, `release30.py` with `GEO_VERSION=3.15 PILOT_OUT=out46r`, release, units,
pops, `check_metros.py`, all ok). 396 tracts changed piece; frozen as pieces release 3.15. Result: 124 sub-metros,
648 districts (645 outside Puerto Rico), 2,185 sub-districts, 13,681 community areas, 3,598 atlas units (3,520
outside Puerto Rico: 2,974 counties whole and 170 counties as 546 pieces).

**Downstream** as in 3.14 (`OLD_RELEASE=3.14 NEW_RELEASE=3.15`, old units in `regions/pilot/base314/`).

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (5 re-cut units); indicator checks passed; map files and list places changed only in Boston; all 33 app checks and all 72 page tests at 1440 and 390 px passed. Published as atlas v368-v373 (six parts, the viewer code last), 2026-12-23.

## Geography release 3.14 (2026-12-22): the Phoenix review

Source: the metro-by-metro review of Phoenix (`regions/pilot/phx_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/UUJJ3AXCkd1yqfSYDacodB). The owner asked for all six first-pass proposals to be
drafted and saved the verdict "draft, all names" with the note "Can we improve compactness esp in Deer Valley & Desert
View district?"; of the two options then added to the page the owner chose "east-west, with Anthem". Edits in
`regions/pilot/out45/edits/a_phoenix.csv` (`phx_review/to_edits.py`, from `build.draft_band(True)`), checked and
applied by `fix45.py` (262 edits, 0 errors, 0 new problems).

**What changed**
- **Sub-metros:** Central, West & South Phoenix and Tempe (1.07M) in place of Central Phoenix & Tempe (645k); West
  Valley (1.23M) keeps Glendale, Peoria & Surprise and Buckeye, Goodyear & Avondale. Four sub-metros as before.
- **Districts (11, was 8):** West & South Phoenix (565k: Maryvale, Laveen & Estrella, South Mountain) apart from
  Buckeye, Goodyear & Avondale (460k; vote spread 26.4 -> 18.8); Mesa (585k) apart from Gilbert & Queen Creek (351k);
  North Phoenix split east-west at about Bell Road: North Central Phoenix (467k: Alhambra, North Mountain & Sunnyslope,
  Paradise Valley Village) and North Phoenix, Anthem & Desert View (381k: Deer Valley & Moon Valley, Desert View &
  Desert Ridge, Anthem, New River & North Gateway); Scottsdale, Fountain Hills & Cave Creek (300k) without Anthem.
  Compactness of the North Phoenix districts 0.23 -> 0.41 and 0.43 -> 0.50; Scottsdale 0.30 -> 0.35.
- **Sub-districts:** Phoenix: South Mountain apart from Phoenix: Ahwatukee Foothills (which stays with Tempe);
  Glendale as South & Central Glendale and North Glendale & Arrowhead (La Fontana Heights (Northwest) stays south: it
  does not touch the north); the four north Phoenix sub-districts above.
- **Install repair:** Northwest Gilbert (Falfa, 35k) is cut off from the rest of Gilbert & Queen Creek, so the
  contiguity repair placed it in Mesa (Mesa 551k -> 585k, Gilbert & Queen Creek 386k -> 351k).
- **Names:** 233 of 235 compass-style or qualified community names replaced by three naming agents (180 flagged for a
  local check; the agents reached web search only, not Wikipedia, city maps or OpenStreetMap); misplaced labels
  corrected ("Arizona City (North)" is rural land between Maricopa and Casa Grande, "Northeast Eloy (East)" is Picacho,
  the Harmony Villa area is Dreamland Villa) and obscure subdivision qualifiers replaced. Not changed: the area named
  "Rio Verde" also takes in the Salt River and Fort McDowell reservation land east of Scottsdale.

**Install** (`install45.sh`: `prep45.py`, `release30.py` with `GEO_VERSION=3.14 PILOT_OUT=out45r`, release, units,
pops, `check_metros.py`, all ok). 789 tracts changed piece; frozen as pieces release 3.14. Result: 124 sub-metros,
646 districts (643 outside Puerto Rico), 2,183 sub-districts, 13,681 community areas, 3,595 atlas units (3,517
outside Puerto Rico: 2,975 counties whole and 169 counties as 542 pieces).

**Downstream** as in 3.13 (`OLD_RELEASE=3.13 NEW_RELEASE=3.14`, old units in `regions/pilot/base313/`), with
`PIECES_ACCEPT_DRIFT=1`, `IAPD_FEED` set to the 21 December adviser feed and the Michigan bank holding company kept at
its 3.12 placement, as in 3.13.

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged (8 re-cut units); indicator checks passed; map files and list places changed only in Phoenix; all 33 app checks and all 72 page tests at 1440 and 390 px passed. Published as atlas v362-v367 (six parts, the viewer code last), 2026-12-22.

## Geography release 3.13 (2026-12-22): the Miami review

Source: the metro-by-metro review of Miami (`regions/pilot/mia_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/TUU4vwgujEDCxS7PKqa13n). The owner asked for all six first-pass proposals to be
drafted and saved the verdict "draft, all names" with four notes: Plantation to the Lauderhill district, Miramar and
Pembroke Pines to the Davie district, Hollywood to the Fort Lauderdale district, Miami Beach to the Miami district.
Edits in `regions/pilot/out44/edits/a_miami.csv` (`mia_review/to_edits.py`), checked and applied by `fix44.py` (328
edits, 0 errors, 0 new problems).

**What changed**
- **Sub-metros:** Miami-Dade in two: Miami, Hialeah & North Dade (1.63M) and Kendall & South Dade (1.17M; id
  `33100-S07`, since `33100-S06` is retired in the registry); Broward (2.01M) and Palm Beach (1.58M) as before.
- **Districts (13, was 12):** Miami, Miami Beach & Key Biscayne; Hialeah, Doral & Miami Lakes; North Dade, Opa-locka &
  Aventura (West Little River and Opa-locka with Miami Gardens); Coral Gables, Westchester & Sweetwater and Kendall,
  the Hammocks & Kendale Lakes (the old Kendall district in two); South Dade; Fort Lauderdale & Hollywood; Lauderhill,
  Plantation, Sunrise & Tamarac; Davie, Weston, Pembroke Pines & Miramar; North Broward; the three Palm Beach districts.
- **Mixed or stretched sub-districts** split as drafted (Brickell and Coconut Grove apart from Key Biscayne; Downtown,
  Edgewater and Little Haiti; the Glades towns apart from the Acreage; Fort Lauderdale beach and west side; Hialeah).
- **Names:** 284 of 293 compass-style or colon-qualified community names replaced by three naming agents (225 flagged
  for a local check; the agents reached web search only); misplaced labels corrected (Coral Ridge, Imperial Point;
  Allapattah, Overtown & Wynwood, Midtown & Omni, Civic Center and Edgewater; Cresthaven, Forest Hill Village and Lake
  Belvedere Estates near Greenacres).

**Install** (`install44.sh`: `prep44.py`, `release30.py` with `GEO_VERSION=3.13 PILOT_OUT=out44r`, release, units,
pops, `check_metros.py`, all ok). 1,156 tracts changed piece; frozen as pieces release 3.13. Result: 124 sub-metros,
643 districts (640 outside Puerto Rico), 2,179 sub-districts, 13,681 community areas, 3,592 atlas units (539 pieces;
3,514 outside Puerto Rico, 2,975 counties whole and 169 counties as 539 pieces). Three count texts left at their 3.11
values in 3.12 (sub-metros in the viewer's rank note, districts on the home page, units outside Puerto Rico) are
corrected with these.

**Downstream** as in 3.12 (`OLD_RELEASE=3.12 NEW_RELEASE=3.13`, old units in `regions/pilot/base312/`), in a fresh
container, so the input cache was rebuilt from the pinned sources:
- 26 TIGERweb tract-layer queries no longer return the pinned bytes; `build_crosswalk.py` gained
  `PIECES_ACCEPT_DRIFT=1` (owner's permission, 2026-12-22), which logs each mismatch to `drifted_inputs.tsv` in the
  cache and goes on. The indicator tables came out identical to 3.12 outside the changed Miami rows.
- The two ERS files refuse the build's plain download (403); fetched with the build's user agent and verified against
  their pins.
- The pinned SEC adviser feed (29 November) has been taken down; `build_list_places.py` reads `IAPD_FEED` (here the
  21 December feed). List places changed only in Miami, apart from one Michigan bank holding company the newer FDIC
  assets no longer matched; its 3.12 placement is kept.

Checks: job, pay and GDP sum checks failed 0; pillar totals unchanged; indicator checks passed; all 33 app checks and all 72 page tests at 1440 and 390 px passed. Outside Miami, the 112 other community files changed only in atlas-wide ranks and quantile edges. Published as atlas v356-v361 (six parts, the viewer code last), 2026-12-22.

## Geography release 3.12 (2026-12-21): the Atlanta review

Source: the metro-by-metro review of Atlanta (`regions/pilot/atl_review/`: diagnostics, draft builder, naming pass,
review page https://claude.ai/artifact/VoD3Ddr8oUC1o45BVfYBUn). The owner asked for all six first-pass proposals to be
drafted and saved the verdict "draft, all names" with no area notes. Edits in
`regions/pilot/out43/edits/a_atlanta.csv` (`atl_review/to_edits.py`), checked and applied by `fix43.py` (171 edits,
0 errors, 0 new problems).

**What changed**
- **Sub-metros:** North Fulton & Forsyth (777k: Sandy Springs, Roswell, Alpharetta, Johns Creek, Forsyth, Dawson,
  Lumpkin and Pickens), a new sub-metro along GA-400; Gwinnett & Barrow (1.12M) and Atlanta & DeKalb (1.49M) in place
  of Gwinnett & Forsyth (1.51M) and Fulton & DeKalb (1.87M). Vote spread inside: Atlanta & DeKalb 32.3 -> 22.8,
  Gwinnett 33.2 -> 24.3.
- **Cobb and DeKalb split:** East Cobb, Kennesaw & West Cobb and Smyrna, Marietta & South Cobb (Cobb was one district
  of 793k); North DeKalb & Decatur and South DeKalb & Stone Mountain.
- **Southern Crescent regrouped:** Clayton & Henry (562k; vote spread 27.0, against 46.1 for the old Clayton, Fayette &
  Spalding); Fayette, Coweta & Spalding (Coweta from West Metro); Rockdale, Newton & Walton (still mixed, 45.5); West
  Metro becomes Douglas, Paulding & Carroll. The Southern Crescent sub-metro itself stays mixed (46.2).
- **Mixed sub-districts:** Covington & Newton County (Butts to Griffin, Jasper to Walton & Morgan); West Cobb's Lost
  Mountain side with Kennesaw & Acworth, leaving Powder Springs & Southwest Cobb (27.7 -> 9.1); Peachtree City &
  Whitewater (vote spread 3.6) apart from Fayetteville & Tyrone (27.0).
- **Atlanta: Southside** (Capitol View, Mechanicsville, Glenrose Heights, Campbellton Road East; 64k) apart from
  Downtown, Midtown & Grant Park.
- **Verdict-build fixes:** two new sub-districts were under the 50k floor on the check's activity (residents plus a
  third of jobs, scaled so the metro's total equals its residents): Atlanta: Southside took Campbellton Road (East)
  from Westside & Cascade, and Fayetteville & Tyrone took Whitewater & Fayetteville (Whitewater alone cut Peachtree City
  in two).
- **Names:** 144 of 150 compass-style or qualified community names replaced by three naming agents (103 flagged for a
  local check); among them misplaced labels corrected (two of three "Pine Hills" are Peachtree Battle and Peachtree
  Park; the "Edgewood & East Atlanta" parts are Candler Park & Lake Claire, East Atlanta & Edgewood, Kirkwood & East
  Lake; "McDonough (East)" holds McDonough Square) and invented base names replaced by real towns in the outer counties.

**Install** (`install43.sh`: `prep43.py`, `release30.py` with `GEO_VERSION=3.12 PILOT_OUT=out43r`, release, units,
pops, `check_metros.py`, all ok). 377 tracts changed piece; frozen as pieces release 3.12. Result: 123 sub-metros,
642 districts (639 outside Puerto Rico), 2,175 sub-districts, 13,681 community areas, 3,591 atlas units (538 pieces).

**Downstream** as in 3.11, with the pillar move from 3.11 (`OLD_RELEASE=3.11 NEW_RELEASE=3.12`, old units in
`regions/pilot/base311/`), and `build_makeup_json.py` after the community files.

Checks: job, pay and GDP sum checks failed 0 (3,513 units; QCEW rows 55,454 and 55,464); pillar totals unchanged (within 1e-8); indicator checks passed; all 33 app checks and all 72 page tests at 1440 and 390 px passed. Published as atlas v349-v355 (seven parts, the viewer code last), 2026-12-21.

## Separation rule (owner, 2026-12-20; for geography release 3.5)

A part of a sub-metro that lies across a state line, or on an island linked to the rest only by bridges and ferries,
stands as its own sub-metro when it has 450,000+ residents. Such a sub-metro may hold a single district (it then shares
the district's name) and may sit below the usual 600k floor; check_metros.py's natural sub-metro range starts at 450k.
What remains joins a neighbouring sub-metro when it would fall to a single district. Areas already their own sub-metro
(Manhattan, Long Island's counties, Metro East) are unaffected; state-line parts under 450k stay (St. Paul & East Metro's
Wisconsin counties, 141k; Fairfax, Loudoun & Arlington's West Virginia county, 63k).

The seven cases (edits in `regions/pilot/out36/edits/a_separation.csv`, checked by `fix36.py`: 20 edits, 0 errors):

| Metro | New sub-metro | Remainder |
|---|---|---|
| New York | Staten Island (501k; 35620-S38) | Brooklyn (2.65M) |
| Portland | Clark County & Vancouver (544k; 38900-S03) | Portland (786k) |
| Chicago | Northwest Indiana (728k; 16980-S21 renamed) | South & Southwest Cook joins Will & Kendall: Southland, Will & Kendall (1.71M) |
| Philadelphia | Wilmington, New Castle & Cecil (695k; 37980-S09 renamed) | Chester County joins Montgomery & Bucks: Montgomery, Bucks & Chester (2.09M) |
| Washington | District of Columbia (693k; 47900-S08) | Prince George's & Charles (1.15M) |
| Boston | Southeast New Hampshire (459k; 14460-S07) | Essex County (826k) |
| Charlotte | York & Lancaster (453k; Lancaster County moves into York, Lancaster & Chester) | Union & Anson join the outer counties: Cabarrus, Iredell, Gaston & Union (1.25M) |

Tooling: `fix36.py` (fix34 on the 3.4 base; move_d may name a new sub-metro, rename takes "submetro"), `prep36.py`
(also writes submetro_names.csv, which prep31.py now reads for new or renamed sub-metros), `install36.sh`.

## Sub-metro floor splits (owner, 2026-12-20; for geography release 3.5)

With the separation rule's 450k floor, `regions/pilot/floor_review/scan.py` tried every two-way split of the 99
sub-metros into contiguous unions of whole districts of 450k+ (249 options) and scored the population-weighted spread of
the 2024 margin and of log median income inside units, and compactness (`candidates.csv`). Splitting almost always
lowers spreads, so the shortlist kept splits that set a recognisable city or county apart from a ring that differs
clearly, without making shapes worse. Rejected: Detroit from the rest of Wayne, Central Houston, and Plano from the rest of
Collin (each leaves a ring round the core), Brooklyn and Manhattan (boroughs stay whole); Minneapolis & West Metro
would split well but both halves are over 1M (not a floor question). The owner took all 11 (edits
`regions/pilot/out36/edits/c_floor.csv`; several new sub-metros are single districts):

| Metro | New sub-metro | Remainder | Vote spread (pts) |
|---|---|---|---|
| Baltimore | Baltimore City (569k) | Baltimore County & Harford (1.11M) | 40.6 -> 29.4 |
| St. Louis | St. Louis City & North County (724k) | West & South County (544k) | 32.6 -> 19.5 |
| San Francisco | Oakland, Berkeley & Alameda (685k) | Hayward, Fremont & Tri-Valley (953k) | 20.2 -> 8.4 |
| Seattle | Seattle (628k) | South Seattle, Renton & Burien (512k) | 17.4 -> 12.0 |
| Atlanta | Cobb County (793k) | Cherokee, Bartow & West Metro (1.10M) | 36.5 -> 28.1 |
| Detroit | South Macomb (575k) | North Macomb, St. Clair & Lapeer (560k) | 21.8 -> 15.1 |
| Washington | Loudoun & Jefferson (512k) | Fairfax, Arlington & Alexandria (1.61M) | 17.6 -> 12.8 |
| Orlando | Seminole County (491k) | Lake County (456k) | 16.8 -> 12.8 |
| Los Angeles | Westside (591k) | South Bay & Harbor (725k) | 20.0 -> 15.7 |
| Phoenix | Central Phoenix & Tempe (644k) | Scottsdale & North Phoenix (1.15M) | 24.8 -> 17.5 |
| New York | Ocean County (673k) | Monmouth County (651k) | 26.2 -> 21.1 |

