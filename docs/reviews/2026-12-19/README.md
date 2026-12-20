# Five-reviewer pass, 2026-12-19 (atlas v288)

Five independent read-only reviews of the live atlas (v288) and the repository. Full reports in this folder:
`geography.md`, `naming.md` (+ `naming_proposals.csv`, 292 proposed renames), `ux.md`, `data.md`, `wildcard.md`
(task-based review by three user personas). Screenshots and analysis scripts were left in the session scratchpad.

## Consolidated findings, by fix batch

### 1. Wrong numbers on screen (high): fixed 2026-12-19, live as v289-v291 (see layers.md, "Wrong-number fixes")
- Population change 2020-25 wrong for 9 metros, 18 districts, 9 counties and 16 pieces: pieces of newly split counties
  take the whole county's April 2020 base (`regions/atlas/build_indicators.py`, `pop_base2020`). Columbus shows -2.4%
  (true +4.8%), Springfield MO -11.3% (+5.3%), Charleston -7.5% (+11.2%). Feeds the peer finder too. Confirmed.
  Found by the data and task-based reviews independently.
- Industry job shares below unit level do not add up: 54 community areas over 100% (government 228% in Northwest
  Redland), 795 over 105%, 47 sub-districts outside 95-105%. Rake sectors to the total.
- Industry shares blank for the biggest metros (information blank in 75 of 113 metros, manufacturing in 38).
- Personal income stored as $0 instead of blank in 217 community areas.
- GDP and personal income blank for 50 Virginia combined areas and Maui while pillar views split them.
- Turnout: Puerto Rico 0.0 instead of blank; blank across Connecticut (2022 tract codes).
- Michigan local momentum is 2019-21 graded against others' 2019-24.
- Rates over 100% (religion, turnout, transfers) in some small areas.

### 2. Rule and wording conflicts: race decided 2026-12-19 (keep the viewer, fix the wording; layers.md)
- The Metro Viewer's "most similar areas" compares race and ethnicity by default and ranks and maps race shares (since
  v233); the home page, About and registry say race is never used to rank. Pillars, typologies and indices pass the rule.
- Settlement profile shares use the six base classes under labels the nine-class map also uses.

### 3. Names: fixed 2026-12-19 as geography release 3.3.1 (343 renames; geography-pilot.md), live as v293-v295
- 38 county-piece names cite places outside the piece (Treasure Island as "East Oakland & Alameda", Longboat Key as
  "South Bradenton…"); they top national rankings under those names.
- Mojibake: "PiÃ±on Hills & Wrightwood", "La CaÃ±ada Flintridge".
- 14-18 sub-district/district names cite a town held by a neighbour; 319 community areas cite a town with none of their
  residents; leftover machinery (26 numbered names, 354 double-compass brackets, 11 repeated places); duplicated
  hospital/airport names in typologies.

### 4. Local geography: fixed 2026-12-20 as geography release 3.4 (323 edits; geography-pilot.md), live as v296-v300
- 8 community areas with a stray detached tract; Brunswick MD in the wrong sub-district; Lakewood OH split into a
  Cleveland district.
- Downtown districts inside horseshoe districts (Denver, Indianapolis, Austin) and rings round small cores
  (Bakersfield, Springfield MO, Lexington); principal cities split although under the ceiling (Lexington, Madison,
  Little Rock); Gig Harbor district of 74k.
- Towns placed in a city's units (Decatur GA, Wauwatosa, Grand Prairie); 23 towns split between sub-districts, 60
  small towns split between community areas; special sites split in two.

### 5. Interface: fixed 2026-12-20 except data bundles, URL state and spelling (layers.md, "Interface fixes"), live as v301
- The Metro Viewer legend hides 19-46% of the metro; map fit ignores it.
- Clicking an area scrolls the whole page 246 px (`scrollIntoView` in metro-view.js).
- Phone: controls take 70-81% of the first screen; nested scrollers in the Metro Viewer.
- Keyboard and screen readers cannot open Metro Viewer areas.
- Badge text contrast (white on yellow 1.6:1); colours shared between centre functions and neighbourhood types.
- Terminology: "Color by" / "Shade by" / "Colour the map by", mixed US/UK spelling, 2019-24 vs 2019-25.
- Data weight: 33-40 MB raw per metro in the Metro Viewer.

### 6. Stale text
- Indicator count "70" / "82" (85 served), "1,621 subareas", "3,431 atlas units", community area sizes 12-50k vs
  10-35k, `docs/specs/atlas-indicators.md`.

### 7. Product gaps (task-based review: 5 of 15 tasks fully answered)
- No comparison table for 3-5 places; no search below metro level; no export, copy-link or citation; no list of centres
  and employment districts with their job change; no job-access measure; no margins of error shown.
- **Built 2026-12-20, published as atlas v302-v303 (with the page's downloads capability):** a comparison of up to five areas (any level, any metro, kept in the link,
  seeded from the most similar areas); one search box for every metro, sub-metro, district, atlas unit, sub-district,
  community area, business centre and employment district (typos and partial names allowed); the pillar views' search
  takes partial names; CSV downloads of the area table, the comparison and a metro's centres and districts; Copy link
  & citation; each metro's centres and districts listed with jobs and their 2019-24 change (also in the map cards).
  Still open: a job-access measure and margins of error on screen.
