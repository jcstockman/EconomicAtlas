# Data and content review: Metro Economic Atlas (live v288)

Reviewer 5 of 5, data and content. This is a review only. Nothing was edited, committed or published.
Scope: the indicator tables at every level (`regions/atlas/indicators_*.csv`, catalogue, `measures.yaml`), pillar
momentum, the typology outputs, the built app (`scratchpad/app44`, the same as live v288: `data/places/indicators.json`,
community files, `data/registry.json`, `js/*.js`), and the method docs.

**References.** The network proxy blocks api.census.gov and FRED, so live websites could not be read. Every reference
figure comes from the official source files already in `scratchpad/xw_cache`:
- Census Vintage 2025 county and sub-county estimates (`co-est2025-alldata.csv`, `sub-est2025_*.csv`)
- ACS 2020–2024 table files (`acsdt5y2024-*.dat`)
- BLS QCEW 2025 annual singlefile
- BEA CAGDP2 and CAINC4 for 2025
- County Health Rankings 2026 supplement

Scripts and intermediate outputs are in `scratchpad/review5/work/`.

## Summary

Most of the arithmetic holds up:
- **Adding up.** Units add up exactly to counties. Community areas add up to sub-districts, sub-districts to districts and districts to metros for population (2020 and 2025), households, jobs and establishments.
- **Shares.** The eight race shares and the six settlement shares sum to 100% everywhere.
- **US row.** It matches the published national figures for:
  - population 2025 (341,784,857)
  - households
  - poverty (12.45%)
  - personal income ($26.327T) and per capita income ($77,028)
  - median home value
  - QCEW jobs, once Puerto Rico and the Virgin Islands are removed
- **Counties.** 16 well-known counties reproduce their source files exactly for population, poverty, jobs, wages and GDP.

Ten city spot-checks agree within about 1%, as do the medians estimated from brackets.

Several real problems remain, though. Four of them are visible in the live app at metro level:
1. **Population change is wrong for 9 metros.** Examples: Springfield MO shows −11.3% (true +5.3%), Charleston SC −7.5% (+11.2%) and San Antonio +3.0% (+10.0%). The same error hits 18 districts, 9 county rows and 16 county pieces.
2. **Industry job shares do not add up below unit level.** Some community areas show government at 228%. Shares sum to more than 105% in 795 community areas and to as much as 128% in sub-districts.
3. **Industry shares are blank for the largest metros.** Information is blank in 75 of 113 metros, including New York, Chicago, Dallas, Houston, Atlanta, Washington, Philadelphia and San Francisco. Manufacturing is blank in 38. The community areas inside those metros do show the shares.
4. **Personal income is shown as $0 for 217 community areas.** This includes residential Brentwood and Wyandanch on Long Island (about 77k residents).

There are also several medium issues:
- data gaps: Virginia and Maui GDP and income; Connecticut turnout
- Puerto Rico turnout shown as 0 instead of blank
- Michigan's job momentum biased by a different period
- settlement shares that use other definitions than the map under the same labels
- rates above 100%
- user-visible text that is stale or contradicts itself: indicator counts (70, 82 or 85), "1,621 subareas", "3,431 atlas units", and "race and ethnicity never used to rank" while the Metro Viewer ranks race shares by default

**Race rule.** Pillars, typologies and indices pass: no race, ethnicity, birthplace, vote or religion field is read. Only the "most similar areas" feature uses race shares, and it does so by default. That is an owner decision (2026-12-04), but it is not described consistently.

---

## Findings

### High

**H1. Population change wrong wherever a county was newly split into two pieces (9 counties)**
- File and code: `regions/atlas/build_indicators.py:321`. `comp[k]["pop_base2020"] = tbase[k] if k in tbase else float(est[county][0])`. When a piece's tracts are missing from `tract_pop2025.csv` (`te.load()`), each piece takes the whole county's estimates base.
- Field: `pop_change_2020_25`. Subareas and community areas are correct, because their base comes from tracts.
- Affected areas:

| Level | Area | Atlas | Expected (V2025 base→2025) |
|---|---|---|---|
| Metro | 44180 Springfield MO | −11.27% | +5.31% |
| Metro | 16700 Charleston SC | −7.46% | +11.21% |
| Metro | 19780 Des Moines | −6.26% | +6.91% |
| Metro | 36420 Oklahoma City | −4.25% | +6.11% |
| Metro | 18140 Columbus OH | −2.43% | +4.82% |
| Metro | 28140 Kansas City | −1.22% | +3.59% |
| Metro | 33460 Minneapolis | −1.08% | +2.71% |
| Metro | 46140 Tulsa | +0.76% | +5.31% |
| Metro | 41700 San Antonio | +3.00% | +9.96% |
| Sub-metro | 33460-S07, 41700-S04 | −3.03, −1.16 | +2.9, +12.7 |
| Districts (18) | e.g. 16700-D08 Greater North Charleston | −47.99% | +11.5% |
| Districts | 41700-D25 Comal County | −32.78% | +28.5% |
| Counties table | 29043 Christian MO | −45.56% | +8.87% |
| Counties table | 45035 Dorchester SC | −44.71% | +10.58% |
| Counties table | 19049, 27171, 29165, 39045, 40017, 40113, 48187 | −39 to −49% | +2 to +21% |
| Pieces (16) | 39045-02 −91.3%, 48187-02 −91.0%, 40113-04 −88.0%, 40017-05 −84.4%, 45035-02 −81.8%, 19049-02 −75.4% | | county growth |

- Live: `indicators.json` metros 44180 holds −11.27.
- Fix:
  - Give these pieces tract bases. Add their counties to the sub-county tract estimate file, or share the county base by 2020 tract population.
  - Add a check: |pop_change − (pop2025/pop2020 − 1)| < 2 points, unless the county is on the census-versus-base list.

**H2. Industry job shares inconsistent at sub-district and community level (sum well above or below 100%)**
- Fields: `share_jobs_government`, `share_jobs_10xx`. Below the unit level, numerator and denominator come from different keys: the sectors and `qcew_jobs_gov` versus `qcew_jobs`, in `components_communities.csv` and `components_subareas.csv`.
- Community areas:
  - 54 have a share above 100%.
  - Of the 11,183 with complete shares, 795 sum to more than 105% (12.6M residents, 4.9M jobs) and 439 to less than 95%.
  - Examples:
    - 47900-SD018-02 Northwest Redland: 16,352 residents, 1,690 jobs, government 227.8%, sum 307%. The components hold gov 3,849 against total 1,690.
    - 12580-SD018-05 Edgemere: government 225.8%, sum 287%.
    - 51710-71002-07 Brambleton: government 118.6%, sum 141%.
    - 06037-02-03776-03 Westwood & West LA (West): 101.7%, sum 118.6%.
    - 46520-SD009-01 Schofield Barracks: 102%, sum 168%.
    - 47145-05 ORNL: professional services 245%.
- Sub-districts: 47 lie outside 95–105%.
  - 31080-SD093 Van Nuys & Sherman Oaks (199k residents): sum 127.7% (sectors 86.4k against total 67.7k).
  - 31080-SD095 Sun Valley: sum 129.6%.
  - 31080-SD023 Burbank: sum 85.2%.
  - 45300-SD033 University Area: sum 84.5%.
- Units: 40113-04 North Tulsa sums to 111%. Districts and metros are fine.
- The likely cause is the payroll move (release A) and the separate government keys, which change the total and the sector keys differently.
- Fix: rake the 11 private supersectors plus government to `qcew_jobs` at each sub-unit level, or derive the total from the parts. Add a check that the shares sum to 100% ± 0.5.

**H3. Industry shares blank for most large metros (all-or-nothing rule on withheld county cells)**
- Field: `share_jobs_1022` (Information) is blank in 75 of 113 metros, including New York, Chicago, Dallas–Fort Worth, Houston, Atlanta, Washington, Philadelphia, San Francisco, Minneapolis, Denver, Charlotte and Baltimore.
- Other blanks:

| Measure | Metros blank | Examples |
|---|---|---|
| Manufacturing (1013) | 38 | New York, Chicago, Atlanta, Washington, Philadelphia |
| Finance (1023) | 39 | Chicago, Houston, Washington, Philadelphia, Denver |
| Construction | 51 | |
| Mining | 64 | |
| Other services | 45 | |
| Information, districts | 173 of 617 | |

- 41180 St. Louis also has a blank government share, because the 744-job Calhoun County IL has withheld cells.
- The community areas inside those metros do show the shares, which is inconsistent when you drill down.
- Stale doc: `docs/specs/atlas-indicators.md:176` says "Information in 18 metros".
- Fix:
  - Use the residual allocation already proposed in the doc (private total minus published supersectors, shared by keys), or BLS's published MSA-level QCEW rows for metros.
  - At minimum, blank a metro only when the withheld counties hold more than x% of its jobs.

**H4. Per capita personal income shown as $0 (not blank) for 217 community areas, including residential ones**
- Fields: `personal_income` and `pc_personal_income` are 0.0, and `share_income_transfers` is blank.
- Residential cases:
  - 36103-01-03310-01, -02, -06: Southwest, North and Southeast Brentwood (22,555 + 23,154 + 19,059 residents)
  - 35620-SD085-02: Wyandanch & Wheatley Heights (11,952)
  - 36103-02-03304-04: Stony Brook University (10,644)
- There are 30 more cases with 1,000+ residents (prisons and campuses), for example Arizona State Prison & USP Tucson (6,845), Prairie View A&M (6,383), University of Miami (4,543) and Port Newark (6,009).
- Cause:
  - The community-level income key is ACS aggregate household income (B19025).
  - The Suffolk County fill for the 14 tracts missing from the ACS file does not cover the aggregate, so `acs_income_per_resident` is blank there.
  - Group-quarters areas have no household income.
- Live: `communities/35620.json` shows `pc_personal_income: 0` for Brentwood.
- Fix:
  - Return null, not 0, when the key total is 0 or missing.
  - Fill B19025 in the Suffolk remainder as the other counts are filled.

### Medium

**M1. GDP and personal income blank for 50 units (2.59M residents) in BEA combined areas, while the pillars show them**
- Units affected:
  - 48 Virginia units, including 51153 Prince William (502,966), 51177 Spotsylvania and 51003 Albemarle, plus the independent cities
  - 15009 Maui (160,592) and 15005 Kalawao
- Also blank:
  - districts 47260-D12 Newport News & Hampton and 47260-D14 Williamsburg, York & Gloucester
  - 11 sub-districts, for example the four Prince William sub-districts and 47900-SD036 Fredericksburg & Spotsylvania
  - 72 community areas
- Affected fields: `pc_personal_income`, `gdp_per_job`, `share_income_transfers`.
- This is documented (`build_indicators.py:21`, `atlas-indicators.md:45`). However, the pillars already split the same combined areas by jobs (`allocation-keys.md:190`, `layers.md:187`), so the two views disagree. Sub-district 47900-SD036 holds both members of BEA area 51951 (Spotsylvania + Fredericksburg) and is still blank, while district 47900-D35 takes the combined figure.
- Fix: split the combined areas among their members by the pillars' keys (QCEW wages for GDP, residents and ACS income for personal income), tiered "estimated".

**M2. Suffolk County, NY: 14 tracts missing from ACS shown with identical values in four community areas**
- Affected community areas: Southwest, North and Southeast Brentwood, and Wyandanch & Wheatley Heights.
- They share exactly the same ACS rates, from the county-remainder fill (`allocation-keys.md:114`):
  - median household income $115,924
  - poverty 8.8%
  - Hispanic 69.86%
  - home value $464,674
- Their mean commute and income per resident are blank. The reliability flags read `0`, so nothing tells the user the value is not the area's own.
- Stale doc: `atlas-indicators.md:173` still says Suffolk's ACS counts are "about 4% low".
- Fix: flag these values as "county remainder, shared" and grey them like keyed values. Update the doc.

**M3. Local job momentum compares Michigan's 2019–21 change with the other metros' 2019–24 change**
- Source: `regions/typologies/local_momentum.py:48` falls back to an earlier year when a state has no 2024 file (Michigan 2021). Grades are relative to the covered metros' 2019–24 change (+5.6%).
- Michigan community areas (Detroit, Grand Rapids) compared with the rest:

| Measure | Michigan | Elsewhere |
|---|---|---|
| Median change | −1.8% | +5.3% |
| "Steep decline" | 21.6% | 11.4% |
| "Declining" | 29.4% | 20.2% |

- The legend says "(Michigan 2021)" but still grades against 2019–24.
- Fix: grade Michigan against the covered metros' 2019–21 change, or leave it ungraded.

**M4. Settlement shares and the settlement map use different definitions under the same labels**
- The profile's `share_settle_*` still use the six-class rule from `tract_sources.py:43-46`: dense suburb 2,500–5,500, suburb 750–2,500.
- The map, legend and type use the nine-class rule: dense suburb 4,000–5,500, mid-density 2,500–4,000.
- The legend (`metro-view.js:574`) says "The profile gives each area's shares of residents by the six base types". But "Residents in dense suburb tracts" in the profile covers 2,500+, while "Dense suburb" on the map means 4,000+.
- Example: 36103-01-03310-01 shows 66% "urban" residents but is typed compact single-family.
- Fix: publish the nine-class shares, or rename the six-class shares, for example "dense suburb (2,500+; includes mid-density)".

**M5. Puerto Rico turnout stored as 0.0 instead of blank**
- `turnout_2024 = 0.0` for metros 41980 and 72999, districts 41980-D01 to D03 and 72999-D01/D02, and all 78 PR units (live in `indicators.json`). The PR margin is blank, as it should be.
- PR therefore ranks last and shades as zero. San Nicolas Island (06111-11109-06) also shows 0.0.
- Fix: return null when the CVAP or vote denominator is 0 or the area is not covered.

**M6. Turnout blank throughout Connecticut**
- Areas: metros 14860 Bridgeport, 25540 Hartford and 35300 New Haven (2.7M residents), their units, and 166 community areas with 5,000+ residents.
- The CVAP 2024 file uses Connecticut's 2022 tract codes, and `build_politics.py` reads `geoid[-11:]` without the 2022→2020 move that `outcome_sources.py` does for the CDC Social Vulnerability Index (SVI).
- Not documented (`layers.md:770`).
- Fix: apply the Connecticut tract crosswalk.

**M7. Race text contradicts the viewer**
- `atlas_app/js/atlas.js:147` (home page): "Race and ethnicity are never used to rank or type places."
- Registry, Metro Viewer entry:
  - `atlas_app/data/registry.json:113` (Peer finder): "race and ethnicity never used"
  - `:138` notes: "race and ethnicity shares are shown but not ranked or mapped"
- What the viewer actually does since v233 (`layers.md:507-515`): with "Compare by race and ethnicity" on by default, race shares are ranked and mapped like other indicators, and the Overall and People sets of "most similar areas" use four race shares.
- The documented, owner-approved rule is narrower: pillars, typologies and indices only.
- Fix: say exactly that, for example "Race and ethnicity never enter pillar scores, typologies or indices; the Metro Viewer shows, ranks and compares them (switch to leave them out)".

**M8. Stale or contradictory counts in user-visible text**

| Where | Text | Actual |
|---|---|---|
| `atlas.js:132` (home card) | "with every pillar and 70 indicators" | 85 indicators served (`indicators.json` catalogue; `measures.yaml` 85) |
| `metro-view.js:1068` (About/sources) | "Indicators: 82 per area" | 85 (Housing 30, Base 20, Politics & Religion 12, Outcomes 23) |
| `registry.json:67` question (shown on the info page and home cards) | "the 1,621 subareas … with 70 Context and Outcomes indicators" | 2,158 sub-districts, 13,736 community areas, 85 indicators |
| `registry.json:71` | "county pieces of about 0.8M … (pieces release 1.4; subareas release 1.5.3)" | 520 pieces in 170 counties, median 311k, as small as 2,596; geography release 3.3 |
| `registry.json` districts component | "districts 0.25-0.9M (0.35-1.5M where unit-built)" | 74k–971k residents; rule now max(120k, 0.4×target)–1.6×target |
| `registry.json:83` | "Context: Housing 23 indicators" | 30; no Politics & Religion component (12 indicators) |
| `registry.json:119` | settlement "six shares of residents" | the viewer shows nine classes |
| `registry.json:138` notes | "all 3,431 atlas units" | 3,572 (3,494 outside PR); also `metro-view.js:487` and `atlas-geo.js:2` comments |
| `atlas.js:144` | community areas "mostly 12,000–50,000 residents"; "subareas inside them" | `metro-view.js:3/918` say 10,000–35,000. Data: 92.5% of non-special areas are 10–35k, 79.7% are 12–50k. "Subareas" are now sub-districts |

**M9. Rates above 100% from mismatched numerators and denominators, shown without a note**
- Religion (`rel_*`, denominator ACS 2020–24 population): 30 units have adherents above 100%. King County TX 568%, Harmon OK 170%, Stonewall TX 169%, Kiowa CO 160%, Fredericksburg city VA 129%. Evangelical King TX 568%, Catholic Kenedy TX 152%, Latter-day Saints Franklin ID 107%.
- Turnout: Loving TX 334%, Kenedy TX 182%; 81 community areas above 100%, 73 of them with 5,000+ residents. Yulee (West) 142.5%, Waunakee 134.8%, Southeast Doral 132.2%.
- Transfers share of income: 11 community areas above 100%, for example 40140-SD026-03 Central Hemet (Northwest), 14,858 residents, 124%; Corona de Tucson & Vail (NW) 193%.
- Unemployment: 100% at State Road Prison Complex (labour force participation 0.5%).
- `layers.md:771` notes turnout can exceed 100% in small areas, but these are not small, and the viewer shows no note.
- Fix: cap the display at 100% with a "data mismatch" marker, or suppress where the denominator is under a threshold. Document the ASARB congregation-location effect.

**M10. Tiny sliver units carry the district's name rather than the place's, and top national ranks**
- There are 25 county pieces with fewer than 20k residents. Examples:
  - 06075-03 "East Oakland & Alameda" is in San Francisco County (tract 06075017903, Treasure Island).
  - 12115-03 "South Bradenton, Bayshore Gardens & Palma" is in Sarasota County (tracts 12115000801/802, Longboat Key): per capita income $502,416, 75.9% aged 65+, median household income $185,714.
  - 41051-03 "Beaverton, Aloha & Cedar Mill" is in Multnomah County: 86.8% bachelor's, poverty 1.8%, jobs per resident 0.09.
  - 48491-06 "Pflugerville & Wells Branch" (3,107).
- These rank first or last nationally under names that make the values look wrong, for example the lowest share 65+ and the highest bachelor's share.
- Pass to the naming review. Consider marking units under about 20k as "sliver" in rankings.

### Low

- **L1. National row vs headline figures.**
  - Median household income is $81,202, estimated from brackets; the published figure is $80,734 (B19013, +0.58%).
  - Gini shows 0.48 at 2 decimals; published 0.4832 (other levels show 3 decimals).
  - Life expectancy is 77.74, a population-weighted mean of counties; the CHR US figure is 77.55.
  - GDP is $30.697T, the sum of states; BEA's US row in the same CAGDP2 file is $30.861T (−0.53%, overseas federal activity).
  - Use the published national figures, or label the row "sum of states".
- **L2. Medians beyond the ACS top code.**
  - Community medians run up to $318,888 (Scarsdale), $311,184 and $300,836, while ACS top-codes household income at $250,000+.
  - County home values sit above the published ones where the top bracket is large: Manhattan +3.3% ($1,126,474 vs $1,090,500), San Francisco +2.2%.
  - The viewer marks the open bracket (`OPEN_TOP`). Consider showing "$250,000+" or "est." above the top code.
- **L3. "Parks and open space" includes all PAD-US public land** (BLM, national forest): Las Vegas 79.9%, Boise 72.5%, unit 06037-57 Pasadena 90.1%, Skamania 90.6%. The label overstates "parks", and residential net density is inflated where BLM land is removed. Suggest "Parks and public open land".
- **L4. Stale method docs.**
  - `docs/specs/atlas-indicators.md:116-155,173-176` still describes:
    - 64 split counties (now 170), 1,621 subareas (2,158), 8,690 community areas (13,736), 3,315 units (3,572), 314 districts (617), 157 pieces (520), 70 indicators (85)
    - QCEW and BEA left out of community areas (they are now modelled)
    - "No margins of error" (the community files carry MOE flags)
    - Suffolk counts 4% low
    - Information blank in 18 metros (now 75)
  - `build_indicators.py:31` docstring says "the 64 counties split into pieces".
  - `layers.md:36` says 82 indicators.
  - `typologies-integration.md` release B tract counts differ from `out/settlement_v2_tracts.csv`:

| Class | Doc | Output file |
|---|---|---|
| Urban | 12,431 | 12,282 |
| Compact single-family | 3,902 | 3,891 |
| Dense suburb | 7,668 | 7,613 |
| Mid-density suburb | 10,527 | 10,444 |
| Suburb | 10,183 | 9,990 |
| Satellite town | 2,241 | 2,191 |
| Exurb | 5,923 | 5,813 |
| Rural | 2,428 | 2,542 |
| Small town | (omitted) | 537 |
| Satellite towns (count of towns) | 399 | 394 |

- **L5. Repo registry is behind the published one.** `atlas_app/data/registry.json` (built stamp 2026-12-01) differs from the published registry beyond the stamp. The stale text in M7 and M8 is in both.
- **L6. Rates shown for areas with no households.** Example: 36103-02-03304-04 Stony Brook University has 0 households but shows rates. Special areas with tiny populations show medians, for example Chatsworth Nature Preserve (19 residents, $274,070) and Elizabeth Park (24 residents, 100% poverty). They are not ranked, but are still displayed.
- **L7. Default "similar areas" uses birthplace.** The default Overall and People sets include `share_foreign_born` (birthplace), which the typology rule bans. This is an owner choice, so just document it next to the race note.
- **Checked and fine.** Pillar momentum's filled cells, for example Christian County MO industrial jobs 1,549 → 4,454, filled from the state remainder: the viewer (`pillar-view.js:31,1322`) and `momentum_types.py:39` both leave out growth that rests mostly on filled cells.

### Race rule check

| Area | Result |
|---|---|
| Typologies (`settlement_v2.py`, `neighbourhood_types.py`, `jobs_housing.py`, `local_momentum.py`, `momentum_types.py`) | Housing, age, density and LODES only; `check_typologies.py` bans race, ethnicity, birthplace, vote and religion fields. Pass |
| Pillars and indices | SVI theme 3 not read (`build_outcomes.py:24`); HMDA and CVAP race lines not read. Housing carries `hisp`/`wnh`/`bnh`/`anh` as context only, not in any points; diversity index removed from maps. Pass |
| Community-area grouping (`build_community_areas.py`, `community_regions.py`) | 12 features, no race. Pass |
| Peers ("most similar areas") | `overall_r` and `people_r` add four race shares, on by default (`build_community_files.py:75-77`). Owner decision 2026-12-04, but contradicted by text (M7) |

---

## Spot-checks

Atlas values against the official source files (see References above).

| Place | Measure | Atlas | Reference | Source | Diff |
|---|---|---|---|---|---|
| United States (50+DC) | Population 2025 | 341,784,857 | 341,784,857 | V2025 states | 0 |
| United States | Households | 129,227,496 | 129,227,496 | ACS B11001 | 0 |
| United States | Median household income | 81,202 | 80,734 | ACS B19013 | +0.58% |
| United States | Poverty rate | 12.45% | 12.45% | ACS B17001 | 0 |
| United States | Median home value | 332,716 | 332,700 | ACS B25077 | 0.0% |
| United States | QCEW jobs 2025 | 154,750,540 | 155,732,363 (incl. PR, VI) | QCEW US000 | −0.63% (PR+VI, expected) |
| United States | Avg weekly wage | 1,519 | 1,514 (incl. PR, VI) | QCEW | +0.3% (expected) |
| United States | GDP 2025 | $30.697T | $30.861T (BEA US row); $30.697T (sum of states) | CAGDP2 | −0.53% vs US row |
| United States | Personal income 2025 | $26.327T | $26.327T | CAINC4 | 0 |
| United States | Per capita income | 77,028 | 77,028 | CAINC4 | 0 |
| United States | Life expectancy | 77.74 | 77.55 | CHR 2026 | +0.19 yr |
| New York County (Manhattan) | Pop 2025; jobs; GDP | 1,664,862; 2,487,650; $1.121T | same | V2025; QCEW; BEA | 0 |
| New York County | Median household income | 104,970 | 103,931 | B19013 | +1.0% |
| New York County | Median home value | 1,126,474 | 1,090,500 | B25077 | +3.3% (open top bracket) |
| New York County | Life expectancy | 84.68 | 84.68 | CHR | 0 |
| Cook County IL | Median household income | 84,203 | 83,498 | B19013 | +0.84% |
| Los Angeles County (sum of 21 pieces) | Pop; jobs; GDP; poverty | exact | | | 0 |
| Los Angeles County | Median household income | 90,337 | 90,112 | B19013 | +0.25% |
| Harris County TX | Pop, income, poverty, home value, jobs, wage, GDP | exact | | | ≤0.01% |
| Maricopa County AZ | Median household income | 89,723 | 89,300 | B19013 | +0.47% |
| King County WA | All 7 measures | exact | | | 0 |
| Miami-Dade, Fulton GA, Travis, Denver, Suffolk MA, Wayne MI, Philadelphia | 7 measures each | exact except medians | | | medians +0.06 to +0.39% |
| District of Columbia | Median household income | 110,689 | 109,870 | B19013 | +0.75% |
| San Francisco | Median home value | 1,424,832 | 1,394,500 | B25077 | +2.2% |
| Prince William County VA | GDP | blank | $32.67B (with Manassas, Manassas Park) | CAGDP2 51942 | missing (M1) |
| Christian County MO | Pop change 2020–25 | −45.56% | +8.87% | V2025 | wrong (H1) |
| Springfield MO metro | Pop change 2020–25 | −11.27% | +5.31% | V2025 | wrong (H1) |
| Charleston SC metro | Pop change 2020–25 | −7.46% | +11.21% | V2025 | wrong (H1) |
| Burbank CA (sub-district 31080-SD023) | Pop 2025; median household income | 103,030; 97,091 | 102,988; 97,082 | V2025 place; B19013 place | +0.04%; +0.01% |
| Cambridge MA (14460-SD021) | Pop; median household income | 122,567; 131,612 | 122,588; 130,748 | same | −0.02%; +0.7% |
| Santa Monica (31080-SD005) | Pop; median household income | 90,077; 116,072 | 90,082; 114,885 | same | 0.0%; +1.0% |
| Tempe (38060-SD055) | Pop; median household income | 190,889; 80,088 | 190,571; 79,663 | same | +0.17%; +0.5% |
| Alexandria VA (47900-SD010) | Pop; median household income | 160,662; 118,671 | 160,662; 119,681 | same | 0; −0.8% |
| Somerville MA (14460-SD022) | Pop; median household income | 84,250; 132,865 | 84,211; 132,572 | same | +0.05%; +0.2% |
| Hoboken (35620-SD242) | Pop; median household income | 59,385; 178,406 | 59,027; 180,579 | same | +0.6%; −1.2% |
| Beverly Hills (community 06037-02-03731-02) | Pop; median household income | 30,774; 130,292 | 30,764; 132,977 | same | 0.0%; −2.0% |

The county rows show transcription is exact. Bracket medians run 0–1% above the published figure; home values in markets with many $2M+ homes run 2–3% above.

## Stale or wrong text (file:line)

- `atlas_app/js/atlas.js:132`: "70 indicators" (85).
- `atlas_app/js/atlas.js:144`: "subareas inside them"; "mostly 12,000–50,000 residents" (sub-districts; 10,000–35,000).
- `atlas_app/js/atlas.js:147`: "Race and ethnicity are never used to rank or type places" (the viewer ranks them by default).
- `atlas_app/js/metro-view.js:1068`: "Indicators: 82 per area" (85).
- `atlas_app/js/metro-view.js:574`: "The profile gives each area's shares of residents by the six base types" (the shares use different dense suburb and suburb thresholds from the legend above them).
- `atlas_app/js/metro-view.js:551`: Job momentum note "LODES 8 2019 and 2024 (Michigan 2021), against the covered metros' +x%" (Michigan graded against a different period).
- `atlas_app/js/metro-view.js:5, :487` and `atlas_app/js/atlas-geo.js:2` (comments): 82 indicators; 3,431 atlas units.
- `atlas_app/data/registry.json:67` (Metro Viewer question): 1,621 subareas; 70 indicators; no community areas or typologies.
- `atlas_app/data/registry.json:71`: county pieces of about 0.8M; pieces release 1.4; subareas release 1.5.3.
- `atlas_app/data/registry.json` districts component: 0.25–0.9M.
- `atlas_app/data/registry.json:83`: Housing 23 indicators (30); Politics & Religion missing.
- `atlas_app/data/registry.json:113`: Peer finder "race and ethnicity never used".
- `atlas_app/data/registry.json:119`: settlement "six shares of residents".
- `atlas_app/data/registry.json:138`: notes "3,431 atlas units"; "race and ethnicity shares are shown but not ranked or mapped".
- `docs/specs/atlas-indicators.md:116,121,122,127-131,147-155,173-176`: counts and statements listed in L4.
- `regions/atlas/build_indicators.py:31`: "the 64 counties split into pieces" (170).
- `docs/specs/layers.md:36`: 82 indicators (85).
- `docs/specs/typologies-integration.md` (Release B built): tract counts by class and "399 satellite towns" (394).
- `docs/specs/layers.md:770-771`: turnout note omits Connecticut (blank) and Puerto Rico (0.0).
