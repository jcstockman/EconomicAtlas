# Chicago review (2026-12-21)

Owner's answers to the first pass: (1) Chicago neighbourhoods in suburban units move to the city unless their
character matches the adjacent suburbs better than the adjacent city neighbourhoods; (2) split the oversized
districts; (3) split the Southland sub-metro and see where North and West stand after the district changes; (4) run
the naming pass.

- `diag.py [CBSA]`: diagnostics (generalised from the LA review).
- `build.py OUTDIR`: today and the draft (`draft:split`, `draft:one`) with metrics -> `chi_review.json`.
- `naming/`: briefs, instructions and the four agents' proposals for the 353 compass-style community names
  (342 changed, 178 flagged for a local check).
- `page/`: the review page, https://claude.ai/artifact/Uwxdd4U1MCqBFoZcfWBDFr (notes in its `notes` collection).

Character test (standardised 2024 margin, log income, degree share, owner share, log density, shares 65+ and under 18;
race, birthplace and religion not used): most Rogers Park and West Ridge community areas are closer to adjacent city
areas (North Park, Lincoln Square, Edgewater) than to Evanston or Lincolnwood, so they move to a new Chicago: Far
North Side district; Mount Greenwood is closer to Oak Lawn than to Beverly, so it stays with the suburbs; Evergreen
Park (a suburb in a city sub-district) joins Oak Lawn. South Side: three districts were tested (vote spread 18.6)
and two kept (16.5).

Draft 2 (owner: two North/West sub-metros, but more compact sub-metros and districts): Chicago North Side (Far North
Side; Lake View, Lincoln Park & Logan Square; Northwest Side) and Downtown, West Side & Near West Suburbs (Downtown,
West Town & Near West Side; West Side with Belmont Cragin & Hermosa; Oak Park & near west suburbs): compactness
0.16 -> 0.32 and 0.23 -> 0.29. Park Ridge, Niles & Morton Grove to the North Shore district (Northwest Suburbs
0.28 -> 0.40). Will County as one district (0.44) and Kendall, DeKalb & Grundy another (0.36), replacing the
DeKalb-Bolingbrook crescent (0.27). University Park stays in Will (moving its 188 km2 area cut the Will district to
0.30). O'Hare stays in the Northwest Side (moving it lowers the suburban side more than it helps the city side).
