# Geography pilot: activity weights, cores, whole towns, sizes by metro (2026-12-11)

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

## Outputs

`regions/pilot/out/pilot_tracts.csv` (tract → community, sub-district, district, sub-metro), `pilot_areas.csv` (every area: residents, jobs, activity, urban and dense-suburb shares), `pilot_names.csv` (provisional names). IDs are pilot IDs (`<cbsa>-P<district>-<sub-district>-<community>`), not release IDs.
