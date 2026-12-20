# Atlas indicators

Status: draft, 2026-11-28. Built on atlas units (pieces release 1.4), QCEW 2025 (2024 until 2026-12-01) and BEA 2025 (2024 until 2026-12-02) by unit, and the districts and subregions. Scripts and outputs are in `regions/atlas/`.

The atlas publishes one indicator table per level:
- atlas units (3,315);
- districts (255);
- subregions (81);
- metro areas (113: the 112 CBSAs of 500k+ and the rest of Puerto Rico; 58, the CBSAs of 1.0M+, until 2026-11-30).

Every level is computed in the same way from additive components per unit. As a result, a district's figures are exactly its units' figures combined, and any other union of units can be computed the same way.

## Rules

1. **Components are additive counts per unit.** Each one is summed over the unit's members:
   - **Population:** the 2020 census and the Vintage 2025 estimates (`regions/units`), and land area from the 2020 Gazetteer tracts.
   - **ACS 2020–2024:** five-year estimates summed from 2020 tracts. Every unit is a set of whole tracts, so no allocation is needed.
   - **QCEW 2025:** establishments, jobs and wages; government jobs; the 11 private supersectors.
   - **BEA 2025** (2024 until BEA's county release of 2026-12-02): GDP (current and real), personal income, transfer receipts, earnings by place of work and population.
2. **Indicators are components, or ratios of two summed components.**
   - A rate is the sum of its numerators over the sum of its denominators. It is never an average of unit rates.
   - **Medians** of household income (B19001, 16 brackets) and of home value (B25075, 26 brackets) are estimated from the summed brackets. The estimate interpolates linearly within the bracket that holds the median. This follows the Census Bureau's method for medians of combined areas.
     - **Open top bracket (since 2026-12-04).** When the median falls in the top bracket ($200,000+ income, $2,000,000+ home value), linear interpolation has no upper edge. It used to return the edge itself, so 179 community areas and 9 subareas tied at $200,000, and 63 and 8 at $2,000,000; no larger area reaches either bracket. The top bracket is now a Pareto tail, and the median is edge × (households in it ÷ half of all)^(1/α). Two estimates of α give two medians, blended geometrically:
       - **From the two highest brackets.** This estimate runs high. Its α is held at 0.8 or more: where most households are in the top bracket and few in the one below, it falls towards 0 and the median runs away (unbounded, tract estimates reached $1.9M of income and $62M of home value).
       - **From the top bracket's mean.** The mean is the aggregate (B19025 or B25079) less the closed brackets at their midpoints. This estimate runs low.
       - **Weights.** The weight on the first is 0.7 for income and 0.2 for home value. The weights and the floor were fitted on tracts (`OPEN_W`, `ALPHA_MIN` in `build_indicators.py`). The Metro Viewer marks these values as estimated.
     - **Check** (`check_open_medians.py --cache DIR`, against medians the Census Bureau publishes from microdata; only areas whose median is in the open bracket):

       | Test | Areas | Bias | Median error | 90th percentile | Old method (bias) |
       |---|---|---|---|---|---|
       | Income, tracts published at $200,000–250,000 | 1,318 | +0.2% | 2.6% | 7.7% | −7.6% |
       | Income, places (not used to fit) at $200,000–250,000 | 290 | +0.1% | 2.9% | 10.1% | −9.0% |
       | Income, top bracket moved to $150,000, tracts at $150,000–200,000 | 4,660 | −0.2% | 3.1% | 9.3% | −10.4% |
       | Home value, top bracket moved to $1.5M, tracts at $1.5–2.0M | 411 | 0.0% | 1.9% | 7.2% | −9.2% |

       Above the published top codes the Census Bureau gives only "250,001+" and "2,000,001+". The estimate is above $250,000 for 400 of 551 such tracts (119 of 174 places), the highest at $347,187 ($361,404 for places). It is above $2,000,000 for all 231 tracts, the highest at $3.4M. Beyond those limits no published figure checks it, so the highest values are the least certain.
3. **Missing values.** A level's value is missing when any member's component is missing. This happens in three cases:
   - a QCEW or BEA cell withheld at the county;
   - an ACS cell with no estimate;
   - BEA in Puerto Rico, which BEA does not cover.

   Nothing is imputed at this stage.
   - **Government jobs** are QCEW total minus private jobs, both of which BLS always publishes, so a withheld federal, state or local cell does not blank them.
   - **Supersector shares** are blank wherever a member county has that supersector withheld.
4. **BEA combined areas.** BEA reports Virginia's independent cities together with a neighbouring county, and Maui with Kalawao. Since 2026-12-19 each combined area is shared among its members as the pillars share it: GDP and earnings by QCEW wages, personal income, transfers and population by residents (estimated values).
5. **Population, 2025 and change.**
   - **Counties:** the 2025 figure is the Census Bureau's Vintage 2025 estimate. Change is measured from the April 2020 estimates base, as the Census Bureau does. The census count differs from that base by 0.5%+ in 49 counties; in Luce County, Michigan, using the count gave +18.7% instead of −1.2%.
   - **County pieces (the sub-county method):** before this, a piece got its county's estimate shared by 2020 counts, so every piece showed its county's growth rate.
     1. Each 2020 block (PL 94-171) is grown by its area's 2020–2025 growth in the Census Bureau's city and town estimates (`sub-est2025`): the part of a place within a county subdivision where those are estimated (18.5% of residents in split counties), otherwise the incorporated place or the balance of the county (81.5%).
     2. The county's 2025 estimate is shared among its pieces by the grown weights (largest remainder, so pieces add up exactly).
     3. A piece's 2020 base is the county's estimates base times the piece's share of the 2020 count.
     4. A piece's BEA population, the denominator of per capita income, is shared like its 2025 estimate.
   - **Example:** North Collin (McKinney & Frisco) grew 42.6% against 5.2% for South Collin (Plano & Allen), where both showed the county's 21.7% before.
   - **Geography files:** since pieces release 1.4 these figures are also the atlas units' 2025 populations (`regions/pieces/tract_pop2025.csv`), so districts, subregions and the tables agree. Maricopa was re-split, and Pinal County is pinned to the East Valley subregion.
6. **Mean commute time** counts commuters (workers not working from home) only in tracts that have an aggregate travel time (B08013), to match its numerator. 1,016 tracts have no travel time; nearly all are empty or tiny.

## Indicators

The catalogue lives in `regions/atlas/measures.yaml`, the measure registry: each measure's layer, rollup rule and tiers (`docs/specs/layers.md`). The build reads it from there.

The full list is in `indicator_catalogue.csv`, with each indicator's numerator, denominator, scale, source and year. There are 70 (50 until 2026-12-01, 66 until 2026-12-04):

- **Population:** 2020, 2025, change 2020–25, density.
- **Age:** shares under 18 and 65 and over.
- **Origin:** Hispanic; non-Hispanic White, Black, Asian, American Indian and Alaska Native, Native Hawaiian and Pacific Islander, some other race, and two or more races (the last four since 2026-12-04, so the eight shares of ACS B03002 add to 100%); foreign-born. In the Metro Viewer race and ethnicity are compared like the other indicators, with a switch to leave them out (`docs/specs/layers.md`).
- **Households and income:** households; median household income; poverty rate; child poverty rate (since 2026-11-30).
- **Education and work:** bachelor's degree or higher; labour force participation; unemployment rate; uninsured; prime-age (25–54) employment rate (since 2026-11-30).
- **Housing:** owner-occupied share; median home value; renters paying 30%+ of income on rent; households without a vehicle.
- **Commuting:** working from home; mean commute time.
- **QCEW 2025** (2024 until 2026-12-01, when the pillar views had moved to 2025):
  - establishments, jobs, average weekly wage;
  - jobs per employed resident;
  - government share of jobs, and each private supersector's share.
- **BEA 2025** (2024 until 2026-12-02; `apply_bea.py` reads BEA's latest year):
  - GDP (current and real), and GDP per QCEW job (now matching years, 2025 over 2025);
  - personal income, per capita personal income, and the share of income from transfers.
- **Health and mobility** (since 2026-11-30; `outcome_sources.py`, `docs/specs/layers.md` section 15): life expectancy at birth (County Health Rankings March 2026, NCHS 2021–2023, with CDC USALEEP's tract pattern) and upward mobility (Opportunity Atlas), each a weighted mean of 2020 tracts in which every county keeps its published figure. Components `le_weight`, `le_sum`, `mob_weight`, `mob_sum`; a unit with no tract estimate has 0 and 0.
- **Income inequality** (since 2026-12-01):
  - the Gini index of household income (`gini_income`, kind `gini`, rollup `recompute`), computed for any area from its added B19001 brackets and B19025 aggregate household income. It uses the exact decomposition G = G_between + Σ (household share × income share × G_within). Households in a closed bracket are spread evenly across it. The open $200,000+ bracket takes the mean that makes the brackets add up to the aggregate, with a Pareto tail of that mean inside it.
  - households under $25,000 and at $200,000+ (rates over all households in B19001).
  - US: Gini 0.482; 15.0% of households under $25,000 and 13.3% at $200,000+.
  - household income per resident from ACS aggregate household income (B19025 ÷ B01001; since 2026-12-01). It is an exact tract sum at every level, so subareas have a measured income figure, unlike BEA per capita personal income, which subareas take from their parent by allocation keys (US $43,538).
- **Adult health, CDC PLACES** (since 2026-12-01; `regions/atlas/tract_sources.py`):
  - six model-based crude prevalences among adults: obesity, diagnosed diabetes, current smoking, frequent mental distress (14+ days a month), depression, and fair or poor health.
  - Source: the 2025 release (BRFSS 2023, census tracts on 2023 boundaries). Each tract contributes adults × prevalence, so every area is an adult-weighted mean of its tracts.
  - The 2025 release has no estimates for Pennsylvania or Kentucky, so their 4,707 tracts come from the 2024 release (BRFSS 2022). Connecticut's planning-region tract codes are matched to the atlas's 2020 codes on the tract number (all 876 populated tracts match).
  - Food insecurity was left out: the 2025 release lacks it in 11 states, Texas and Florida among them. Puerto Rico is not covered.
  - PLACES' own county estimates are modelled separately and differ slightly from these tract sums; the values are tier *estimated*.
  - US: obesity 33.4%, diabetes 12.0%, smoking 13.3%, frequent mental distress 16.8%, depression 22.0%, fair or poor health 20.2%.
- **Settlement type** (since 2026-12-01; `tract_sources.py`): six shares of residents (ACS B01001) by the type of their tract, plus one category per area, the type holding the most residents (`settlement_type` in the CSVs, `settlement` in `indicators.json`). Each 2020 tract is typed by:
  - the residents per square mile of land of all tracts whose internal points lie within 3 km of its own. This neighbourhood density is at about the scale of a ZIP code, so one block of townhouses in a suburb does not count as a city; at the tract level alone, 25% of DuPage County and 42% of Fairfax read as urban.
  - its jobs per square mile (LODES 8 WAC 2024; Michigan 2021; none for Alaska or Puerto Rico).
  - whether its county is metropolitan (OMB July 2023; Connecticut by planning region).

  The cuts follow Kolko's household-density classes for urban and suburban ZIP codes:

  | Type | Residents per square mile (3 km neighbourhood) |
  |---|---|
  | Urban | 5,500+, or a tract with 10,000+ jobs per square mile and 1,000+ jobs (a downtown; 681 tracts) |
  | Dense suburb | 2,500–5,500, in a metropolitan county |
  | Suburb | 750–2,500, in a metropolitan county |
  | Exurb | 100–750, in a metropolitan county |
  | Small town | 750+, outside metropolitan counties |
  | Rural | under 100 anywhere, or 100–750 outside metropolitan counties |

  - The classes describe density, not position: a dense suburb can lie at a metro's edge.
  - US residents: 19.9% urban, 27.5% dense suburb, 21.2% suburb, 12.9% exurb, 2.4% small town, 16.2% rural.
  - Metro areas: Chicago and New York are urban; Atlanta is suburban; Portland, ME and Lancaster, PA are exurban.

## Outputs

`build_indicators.py --cache DIR` writes:

- `indicator_catalogue.csv`: `indicator_id, label, unit, kind (count | rate | ratio | change | median), numerator, denominator, scale, source, year`.
- `components_units.csv`: every component for every unit, for re-aggregating to any union of units.
- `indicators_units.csv`, `indicators_districts.csv`, `indicators_subregions.csv`, `indicators_metros.csv`: one row per area. Each row has its ID, name and parent IDs (CBSA, subregion, district view, number of units, work inside), followed by the 66 indicators (and, since 2026-12-01, the settlement type).

Rounding: dollars and density to whole numbers, minutes to one decimal, percentages and ratios to two decimals.

Also written:
- `indicators_counties.csv`: the 64 counties split into pieces, each the sum of its pieces, for comparison.
- `indicators_subareas.csv` and `components_subareas.csv` (since 2026-11-29): the 1,621 subareas (918 in county pieces; 703 in 194 whole counties, every county with two PUMA parts of 30k+ in a metro area of 500k+; release 1.5.3). Suffolk County, NY, tracts missing from the ACS files are filled from the county remainder since 2026-11-30 (`docs/specs/allocation-keys.md`, ACS gaps).
  - Population, land and ACS components are summed from their tracts. The 2025 estimate is rounded within each piece.
  - QCEW and BEA are the piece's figures shared by subarea keys (`docs/specs/allocation-keys.md`, Subareas).
  - Subareas add up exactly to their pieces; the build checks population, ACS, jobs, wages, GDP, income and land.
  - Earlier tables are unchanged byte for byte.
- `indicators_communities.csv` and `components_communities.csv` (since 2026-12-02): the 8,690 community areas (`community-areas.md`, release 1.7.1; 8,769 in 1.6.1), groups of whole tracts inside subareas or metro counties.
  - Population, land, ACS, life expectancy, upward mobility, CDC PLACES and settlement components are summed from their tracts, as for subareas: 46 of the 70 indicators.
  - The 2025 estimate comes from the sub-county tract estimates for every metro county (`regions/pieces/tract_pop2025_metro.csv`, `build_tract_estimates.py --metro`; rows of the counties with pieces or subareas are identical to `tract_pop2025.csv`), rounded within each parent so its areas add up to it.
  - QCEW and BEA are left out, with the 24 indicators built on them: at this size they would only be the parent's figures shared by a key.
  - Community areas add up to their parents (population, ACS population, land; checked). They are not in `indicators.json`; `build_community_files.py` writes one file per metro instead (`communities/<cbsa>.json`, with reliability flags and national ranks).
  - Subarea tables and `indicators.json` are unchanged byte for byte.
- `indicators_us.csv`: the 50 states and DC (since 2026-12-01; Puerto Rico had been included outside BEA). QCEW: BLS's national rows less Puerto Rico and the Virgin Islands.
  - BEA figures leave out Puerto Rico, which BEA does not cover.
  - QCEW figures are BLS's national total, which also counts the US Virgin Islands (about 0.03% of jobs), because withheld county cells cannot be added up.
  - An ACS gap in a tiny unit (Kalawao County, 82 residents) is skipped.
- `indicators.json`: every level, the national row and the catalogue in theme order, in one compact file (1.4 MB) for the map. Since 2026-11-29 it also has `land_sqmi` per area and level, for per-square-mile views of counts.

## The atlas map

Since 2026-11-29 the indicators are in the Metro Economic Atlas (`atlas_app/`, `docs/specs/layers.md`, Shared geography and Interface):
- the **Metro Viewer** drills into a metro area and shows the indicators with each pillar's points;
- every pillar can be mapped at atlas units, districts, subregions and metro areas.

`regions/map.html` (published as "Economic Atlas Map") stays as a reference copy and links to the atlas. It reads `atlas/indicators.json`:
- **Shading:** in every view, any indicator can shade the map. Colours are national classes: seven classes, each holding a seventh of a national reference set, so one value gets one colour in every view and area.
  - Rates, ratios, medians and changes use all 3,315 atlas units.
  - Size-dependent counts use every area of the kind drawn: all 314 districts, or all 3,315 units.
  - The geography measures (work inside, residents, jobs in the metro and county views) use all districts or all 157 pieces. The table then shows that indicator in place of its units or population-mix column.
- **Profiles:** clicking a district, a subregion row, the metro total, a piece or the county total opens a profile of all 70 indicators by theme. Each value is shown next to the metro or county (where there is one) and the US, with the area's rank among all its peers in the atlas: 255 districts, 81 subregions, 58 metro areas, 157 county pieces or 64 split counties.
- **Shading from a profile:** clicking an indicator in a profile shades the map by it.
- **United States view:** all 3,315 atlas units, from two files built by `build_us_shapes.py`: `atlas/us_units.geojson` (1.9 MB) and `atlas/us_states.geojson` (state borders). They are plain GeoJSON, so the page needs no library beyond d3.
  - **Shapes:** the 8.6 MB unit shapes, simplified topology-aware with mapshaper (keep 8%, coordinates to 0.001°, so neighbours share borders). Alaska and Hawaii are inset by Albers USA, and Puerto Rico in its own inset. A single state gets its own fit (Alaska a conic projection).
  - **Table:** the ten highest and ten lowest units in view (every unit for a state of 20 or fewer), with the US rank.
  - **Profiles:** a unit's profile compares it with its metro area (if any) and the US, ranks it among all 3,315 units, and links to the unit's metro and county views. With nothing selected, the profile shows the US.
  - **Links:** `#uUS` or `#u<state code>` open the view.

## Checks

`check_indicators.py --cache DIR` (writes `check_indicators.csv`) tests four things. All pass on the 2026-12-01 build:

- **Additivity.** District, subregion and metro population, households and jobs equal the sums of their units.
- **ACS against the county estimates.** For the 3,158 whole-county units, every ACS rate summed from tracts equals the ACS's own county estimate (0.00 points at the median and the 95th percentile). The tract estimates add up exactly to the county.
- **Estimated medians against the published ones.**
  - Household income: 0.65% at the median, 3.2% at the 95th percentile, against B19013.
  - Home value: 0.01% and 0.04%, against B25077.
  - The income gap comes from the Census Bureau's finer internal brackets.
- **Gini index against the published one** (since 2026-12-01). For the 3,158 whole-county units, against B19083, which the Census Bureau computes from microdata: 0.004 at the median and 0.011 at the 95th percentile (limit 0.02). The median signed gap is −0.004.
  - Brackets alone, with a Pareto tail fitted to the two highest brackets, gave gaps of up to 0.16 in small counties: with few households near the top, the tail swings.

## Limits and next steps

- **ACS gap in Suffolk County, NY:** the 2024 ACS tract file has no rows for 14 of Suffolk's 2020 tracts (76,505 residents in 2020). ACS counts summed for Suffolk's pieces, districts and subregion are about 4% low; rates are unaffected. Housing on atlas units corrects for it (`docs/specs/layers.md`).
- **No margins of error.** ACS estimates for small pieces and districts are less precise than for counties; summing the published MOEs (root sum of squares) would give one.
- **Puerto Rico** has no BEA indicators.
- **Withheld QCEW cells** are estimated (2026-12-19): withheld ownerships share the total less the published ones, and withheld supersectors share the private total less the published ones, each by its national total. A county with one withheld cell no longer blanks its metro's industry shares (7,097 supersector cells and 24 private totals filled). Below the unit level the sectors are raked (iterative proportional fitting) so each area's shares add to 100% and each sector adds to its parent's.
- **Years differ by source:** ACS 2020–2024 against QCEW and BEA 2025. Time series are a later step.
