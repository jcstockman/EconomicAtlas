# Atlas layers and the measure registry

Status: adopted 2026-11-29. The layer organization proposed 2026-11-21 is adopted, and so is the pillar regroup proposed on the same date, with the ten changes from the 2026-11-29 review (see "Adopted pillar map").

## Decisions

1. **The atlas has three kinds of data layer.**
   - **Context:** descriptive, no points. It has three groups:
     - Base: jobs, wages, establishments, GDP, income mass;
     - Housing: population, demographics, housing, commuting;
     - Climate.
   - **Functions and Capacities:** the 1,000-point pillars, which are summed. Functions are what places do; Capacities are what they can do.
   - **Outcomes:** rates and medians for residents, weighted by population through their denominators. They are never points.

   Beside the data layers sit reference overlays (a groupings registry), point layers (facilities) and flows.
2. **Every measure has one rollup rule in `regions/atlas/measures.yaml`.** Every rollup uses that rule: to districts, subregions, metros and the US, and to custom areas.

   | Rule | Meaning |
   |---|---|
   | `sum` | add the members' values |
   | `weighted_mean` | add the members' numerators and denominators, then divide; a mean weighted by the denominator |
   | `recompute` | recompute from added components: a change from added start and end values, a median from added brackets |
   | `categorical` | not added; the members' categories are listed, or the largest is taken |
3. **Every value has a tier.**

   | Tier | Meaning |
   |---|---|
   | `official` | published for that area by the source agency, or reproduced exactly from it (county ACS rates from tract sums match the published county figures) |
   | `derived` | exact arithmetic on official values of smaller areas (tract sums for pieces, county sums for districts) |
   | `estimated` | involves a model or allocation (QCEW and BEA allocation keys for pieces, sub-county 2025 estimates, medians from brackets) |

   A measure gives its tier for county units and for county pieces. An area made of several units takes the least certain tier among its members, and is at least `derived`.

## The registry now

`regions/atlas/measures.yaml` (version 1) holds the 82 indicators of `docs/specs/atlas-indicators.md` (70 until 2026-12-07, when presidential votes and religion were added; 50 until 2026-12-01, when income inequality, CDC PLACES adult health, settlement shares and ACS income per resident joined; 66 until 2026-12-04, when the remaining race and ethnicity groups joined):
- **Context/Base:** 20 (QCEW jobs, wages, establishments and industry shares; BEA GDP and personal income).
- **Context/Housing:** 17 (population, age, origin, households, housing, commuting).
- **Outcomes & Opportunity:** 13 (four added 2026-11-30: child poverty, prime-age employment, life expectancy, upward mobility):
  - median household income;
  - poverty, bachelor's degree, labour force participation, unemployment, uninsured and rent burden;
  - per capita income;
  - transfer share of income;
  - child poverty, prime-age employment, life expectancy and upward mobility (section 15).

Each entry gives: id, label, layer, group, theme, unit, kind (count, rate, ratio, change, median), rollup rule, numerator and denominator components, scale, tiers, source and year.

`build_indicators.py` reads its catalogue and themes from the registry. It stops if a measure's kind and rollup rule disagree. Reading the catalogue from the registry instead of from code reproduced the indicator tables byte for byte.

`indicators.json`, the data the map reads, carries each measure's layer, group, rollup rule and tiers. For each level it also lists the areas that contain county pieces, so a value's tier can be shown: county units take the county tier, pieces the piece tier, and aggregates apply the aggregate rule.

Pillar measures (points, mass, intensity, structure, reliability, flows, the size-adjusted residual) join the registry under `functions` and `capacities` as each pillar is rebuilt on atlas units.

## Pillar regroup (proposed 2026-11-21; adopted with changes 2026-11-29)

The proposal:
- **Context:** Base takes Labor's employment and wage mass; Housing; Climate.
- **Functions:**
  - Corporate Power, Finance, Tourism;
  - Industrial & Energy, which takes Infrastructure's generating capacity;
  - Government & Defense, which was Public (state universities and university grants move out);
  - Health Care (NIH moves out).
- **Capacities:**
  - Talent, which was Labor;
  - Universities & Research (new);
  - Innovation & Venture;
  - Infrastructure.
- **Outcomes:** Outcomes & Opportunity, with the Cross-Pillar Indices.
- **Rules:** one source, one pillar; every pillar gets a size-adjusted measure (the residual of log points on log population).

The proposal is being checked against the v1 registry (`atlas_v1/registry.json`, a snapshot of the published Metro Economic Atlas registry) and against the 2026-11-20 factor analysis of 47 component intensities. The checks: double counts of NIH, power and SOC 15/17/19; the university–research factor; manufacturing loading with freight; and Labor components tracking population. The result is recorded here before any pillar is rebuilt.

### Review findings (2026-11-29; all ten changes adopted)

A review against the v1 registry found the proposal's overall shape sound:
- Universities & Research captures the university–research factor.
- NIH is counted once.
- Employment and wage mass move out of points into Base, removing a true duplicate (Base Jobs is the same QCEW series as Labor's employment mass).

It found these problems, each with a proposed change:

1. **"One source, one pillar" can't hold literally**: QCEW feeds 8 point pillars and Base, and ACS feeds 6 pillars. Apply the rule per series and cell (source × table × NAICS/ownership cell) to point pillars only; Context denominators and Flows are exempt.
2. **Universities & Research counts university money two or three times** (HERD plus university grants plus all-recipient NIH), and state universities twice (Higher education jobs plus a separate item). Define it as HERD, plus federal R&D grants to non-university nonprofits (NIH included, so NIH is counted once), plus Higher education. Drop the separate university-grants, all-recipient NIH and state-universities items.
3. **Overlaps the factor analysis didn't show**:
   - federal labs (FFRDCs) are also funded through Federal contracts;
   - SBIR contracts sit inside Federal contracts;
   - state hospitals (QCEW state 622) are in both State government and Health care jobs.

   Subtract state 6112/6113 and 622 from QCEW ownership 2. Keep labs in Government & Defense, or strip the lab operator contracts. Exclude SBIR/STTR actions from contracts.
4. **SOC 15/17/19 counted once**: put all OEWS occupations in Talent and drop Tech workforce from Innovation & Venture.
5. **Moving generating capacity doesn't fix the power double count**, because clean-energy capacity still overlaps generation. Use one power measure (EIA-923 net generation), make clean energy a build-out measure at ≤10%, and keep agriculture. It isn't a double count; it co-loads with energy because both are rural.
6. **Freight stays in Infrastructure.** Its co-loading with manufacturing is partly built in: freight is shared to counties by goods-handling jobs, NAICS 31–33 included. Take 21 and 31–33 out of the freight key.
7. **Broadband**: keep it at its v1 weight (7.5%), not 15%, or move it to Outcomes as a rate.
8. **Population proxies**: without Higher education, Talent is 100% population-tracking components (mass ρ ≥ 0.9). Without NIH, 73% of Health Care follows population. For these two, publish the size-adjusted residual as the headline. Rebuild Health Care around regional service: health jobs above the size-class median, and non-resident Medicare stays.
9. **Size-adjusted residual**: log(points + 1) on log population, fitted on CBSAs (pillar elasticities run from 0.72 to 1.27).
10. **Bookkeeping**:
    - poverty and median income move from Housing to Outcomes (done in `measures.yaml`);
    - Labor's sector structure and commuting flows move to Base;
    - Talent and Universities & Research need Structure and Flows measures;
    - "summed" must not mean an official composite (decision 3);
    - Corporate Power, effectively one measure, is an exception to the component-count checks.

### Adopted pillar map (2026-11-29)

**The rule.** One series per point pillar: a series is one source × table × NAICS/ownership cell. Context denominators and Flows are exempt. Every pillar reports the size-adjusted measure log(points + 1) on log population, fitted on CBSAs. Pillar points are never summed into an official composite (decision 3); a user-weighted view only, labelled.

| Layer | Pillar | Components (v1 source in brackets) |
|---|---|---|
| Context | Base | GDP, personal income, population, jobs and wage mass (QCEW; Labor's employment and wage mass join here), growth; sector structure and commuting flows (from Labor) |
| Context | Housing | growth and migration, cost, supply, prices, migration flows, age and origin |
| Context | Climate | as v1 (its reuse of EIA-923 is exempt as context) |
| Function | Corporate Power | as v1. Exception to the component-count checks: it is effectively one measure. |
| Function | Finance | as v1 |
| Function | Tourism | as v1 |
| Function | Industrial & Energy | manufacturing jobs and output (less pharma and medical devices, 3254/3391, kept in Health Care); agriculture; extraction; refining; one power measure (EIA-923 net generation); clean-energy build-out (under construction or in service since 2021, ≤10%). Manufacturing stays ≥45%. Split on 2026-12-05 into Manufacturing and Energy & Resources (see "Pillar expansion, stage 1"). |
| Function | Government & Defense | federal civilian; military; state government (QCEW ownership 2, less 6112/6113 and 622); federal contracts (less SBIR/STTR actions, and less lab operator contracts unless labs stay here); federal labs (FFRDC), unless their operator contracts are counted under contracts |
| Function | Health Care | rebuilt around regional service: health jobs above the size-class median; non-resident Medicare stays (CMS); physicians; life sciences (3254/3391) |
| Capacity | Talent | bachelor's+ adults (ACS); skilled occupations, all six OEWS groups (11, 13, 15, 17, 19, 29); dynamism (QWI young-firm hires). Headline: the size-adjusted measure. |
| Capacity | Universities & Research | HERD; federal R&D grants to non-university nonprofits (NIH counted once here); higher-education jobs (IPEDS, QCEW 6112/6113) |
| Capacity | Innovation & Venture | invention (patents); risk capital (Form D, SBIR); formation (BFS). Tech workforce leaves for Talent. |
| Capacity | Infrastructure | air passengers, air cargo, ports, freight (FAF, with a key of NAICS 42 and 48–49 only), logistics workforce, transit, broadband at its v1 weight (7.5%) |
| Outcomes | Outcomes & Opportunity | rates and medians (poverty, median income, real income, prime-age employment, mobility, life expectancy) with the Cross-Pillar Indices |

**Each pillar still needs:** Structure and Flows measures for Talent and Universities & Research, which v1 lacks. Built on 2026-11-29 (Pillars on atlas units, 13 and 14); Outcomes & Opportunity on 2026-11-30 (15).

## Interface (decided 2026-11-29)

The interface work goes into the Metro Economic Atlas, the product under adopted decision 1. The Economic Atlas Map's US, metro and county views, area profiles and 46 indicators become that atlas's geography layer and its Context and Outcomes data. The Economic Atlas Map then points to the atlas.

**Done 2026-11-29, then reshaped the same day** (see Shared geography). A first version folded the Economic Atlas Map in as a **Places** entry with its three views. It then became:
- the **atlas geography in every pillar**;
- the **Metro Viewer**, with Places' United States and county-pieces views moving to the pillars' atlas-unit level.

The Economic Atlas Map opens with a link to the matching place in the atlas, and stays as a reference copy.

Next: the pillars are rebuilt one at a time on atlas units (adopted pillar map). Each rebuilt pillar's own unit values replace its keyed ones.

## Pillars on atlas units

The pillars are rebuilt one at a time on atlas units, in the order of the adopted pillar map. A rebuilt pillar publishes its own unit file (registry `files.units`). The atlas then uses it in place of the keyed interim rows at every atlas level, and the panel says the pillar is built on atlas units.

**1. Economic Base (v2.0, 2026-11-29).** `regions/pillars/build_base_units.py` (`make base`) writes `base_units.json`, published as `data/pillars/base/units.json`. Whole-county units keep their published county rows. The pieces of the 55 split counties take each field by the adopted allocation method for the field's own year:

| Fields | Piece share of the county from |
|---|---|
| jobs, jobs25 · jobs24 · jobs19 | QCEW total jobs allocated sector by sector, 2025 · 2024 · 2019 (`apply_qcew.py --year`) |
| wages25 · wages24 | QCEW total wages allocated sector by sector, 2025 · 2024 |
| gdp | BEA CAGDP2 GDP 2025 (2024 before 2026-12-02), allocated by industry |
| rgdp2025 · rgdp2024 · rgdp2019 | BEA CAGDP9 real GDP allocated by industry, 2025 · 2024 · 2019 (`apply_bea.py --year`) |
| pi, pi2025, rpi2025 · pi2019 | BEA CAINC4 personal income allocated by component, 2025 · 2019 |
| pop, pop2025 | 2025 sub-county population estimates |
| pop1664 · ad25 | ACS 16+ less 65+ · ACS 25+, summed from tracts |

Pieces add up to their county in every field (largest gap 8×10⁻¹⁰). Connecticut's Capitol region (09110) has no 2019 QCEW row and no 2019 BEA row, so it uses 2024 QCEW and 2025 BEA shares for those years.

**Sector structure** moves from Labor into Base, as the adopted map says. QCEW 2025 jobs by sector are on atlas units, in the columns of Labor's `sectors.json`, and the pillar views use them at atlas levels in place of keyed sector rows.

**What changes:** under the interim keys every piece showed its county's growth rate. For example, both Manhattan pieces showed −1.6% jobs and +9.4% real GDP since 2019. Now Midtown & Lower Manhattan shows −1.7% and +9.9%, and Uptown −0.9% and +5.6%. The 16–64 population now follows each piece's age structure (Far West Valley 396k, not the 468k a population key gave).

**Not yet on atlas units:** Base's commuting flows (the flow files are county to county), and Puerto Rico, which the county file leaves out.

**BEA 2025 refresh (2026-12-02).** BEA published 2025 county GDP (CAGDP2, CAGDP9) and personal income (CAINC4, CAINC5N) on 2026-12-02.
The pieces and inputs were re-pinned in `regions/pieces/inputs/manifest.csv`.
- **Base county rows.** The Economic Base county file came from the v1 pipeline, which is not in this repository, so its BEA fields were rebuilt by a new script, `regions/pillars/build_base_counties.py` (writes `base_counties.json`, published as `data/pillars/base/counties.json`).
  - It reads BEA's latest year (Y = 2025, P = Y − 1 = 2024, B = 2019) and keeps the other fields (Census V2025, ACS, QCEW) from the previous file, which is kept as `regions/pillars/inputs/base_counties_2024.json`.
  - Fields:

    | Field | Source |
    |---|---|
    | gdp, pi | 2025, $ millions |
    | rgdp2019, rgdp2024, rgdp2025 | real GDP, chained 2017 dollars |
    | pi2019, pi2025 | personal income |
    | pop2025 | BEA's population, the denominator of income per resident |
    | rpi2025 | 2025 income ÷ the county's 2024 regional price parity |

  - BEA's 2025 parities were not yet published on 2026-12-02 (MARPP and SARPP still end in 2024).
  - Run on BEA's 2024 release, the script reproduces the published 2024 file exactly, with three exceptions:
    - BEA's combined areas, which differ by up to 0.01%;
    - Chugach and Copper River in 2019, now Valdez-Cordova's 2019 value split by their 2020 shares;
    - nothing else.
  - Growth is now 2024–25 for one year and 2019–25 since the pandemic, matching QCEW's 2019 base. The viewer keys `gg5` and `ig5` keep their names for links.
  - GDP per job is 2025 GDP ÷ 2025 jobs, so the years now match.
  - Real income per resident is 2025 income at 2024 price levels until the 2025 parities appear.
- **Base atlas units.** `build_base_units.py` reads `base_counties.json` and BEA's year from it. It allocates pieces with `apply_bea.py` for 2025 (the default, latest year), 2024 and 2019 (`--year`; the 2023 files are retired).
- **Industrial.** Manufacturing and mining GDP now use BEA 2025 (`regions/pillars/bea_sector.py`), filled as in v1:
  - published cells as they are;
  - BEA's combined areas split by the members' jobs in the industry;
  - suppressed cells share their state's residual by jobs in the industry.

  On BEA's 2024 release this reproduces v1 to within a few cents in all but about 100 counties, and to within 0.1 points everywhere. The manufacturing and extraction points (22.5% · 12.5%) are recomputed from the 2025 values in both `build_industrial_units.py` and the regroup. Refining comes out of 2025 manufacturing GDP by its state's 2025 petroleum and coal value added (SAGDP2 line 31). $85.3B of the refinery states' $141.5B comes out, and 6 of 82 refinery counties reach the 90% cap. Farm receipts stay on CAINC45 2022.
- **Outcomes and the indicators.** These already read BEA's latest year from `apply_bea.py`: personal income, transfers, GDP, real GDP and per capita income are now 2025 (`measures.yaml`, `build_outcomes.py`).
- **Interim keyed fallback.** `data/geo/units.json` was not rebuilt. Base reads its native unit file, so it is not affected, and `build_atlas_geo.py` already stops on a newer Housing field (`hm_app`, no key) whether or not BEA changes.
- **Not refreshed.** These are separate BEA releases:
  - regional price parities (2024);
  - the outdoor recreation satellite account (ORSA 2024, Tourism);
  - farm receipts (CAINC45 2022);
  - CAINC35 transfer detail and CAEMP25N, which still end in 2022.

**2. Housing & Demographics (v2.0, 2026-11-29).** `regions/pillars/build_housing_units.py` (`make housing`) writes `housing_units.json`, published as `data/pillars/housing/units.json`. Whole-county units keep their published rows. The pieces take each county value times their share from the source that measures the field:

| Fields | Piece share of the county from |
|---|---|
| acs_pop, u18, a2544, a65p, fb, fb_u, hisp, wnh, bnh, anh, onh, pov_u, pov, hh, own, rent, hu, vac, burd, burd_u | ACS 2020–2024 counts summed from tracts (the county figure is the sum of its tracts) |
| pop25 · pop20 · pop24 | 2025 sub-county estimates · the tracts' April 2020 estimates base · the 2020 share moved toward the 2025 share by the time elapsed |
| births · deaths · intmig | women 15–44 · residents 65+ · foreign-born residents who entered in 2010 or later (ACS) |
| dommig | the piece's population change less natural increase and international migration, so its accounts close; the county's remainder (the Census Bureau's residual) shared by population |
| permits · permits1 · permits5 | homes built in 2020 or later: all (B25034) · single-family · 5+ units (B25127) |
| hpi_w5 · hpi_w1 · hpi_n | FHFA's annual ZIP5 index (developmental), each ZIP spread over its ZCTA's tracts by owner homes and land; the piece's owner-weighted change, shifted so the county's owner-weighted mean equals its published change; owner homes |
| med_age · med_rent · med_inc · med_val | summed tract brackets (B01001 · B25063) · the atlas indicators (B19001, B25075 brackets) |

The unit file also has medians for the atlas levels:
- **Whole counties:** their published medians.
- **Districts and subregions:** medians from summed brackets.
- **Metro areas:** the published CBSA medians.

Housing's panels now show medians at every atlas level.

Pieces add up to their county in every additive field (gap 4×10⁻⁶).

**ACS gap in Suffolk County, NY:** the 2024 ACS tract file has no rows for 14 of Suffolk's 2020 tracts (76,505 residents in 2020), though its county figures include them. Housing scales each Suffolk piece's ACS sums by its 2020 population over that of its tracts with ACS rows. The atlas indicators still sum the tracts as published, so their Suffolk household counts are about 4% low; rates are unaffected.

**What changes:** pieces have their own growth paths. North Collin grew +42.6% (domestic migration +32.9%) and South Collin +5.2% (−3.5%). Westside home prices rose 26% since 2020, against 48% in Santa Clarita & Antelope Valley. Medians differ by piece: Central, South & West Phoenix is 31.3 years old, the Far West Valley 41.9. NYC's pieces still share one growth rate, because the Census Bureau estimates New York city as a single place within each borough.

**Not yet on atlas units:** migration flows, which are county to county.

**3. Climate & Environment (v2.0, 2026-11-29).** `regions/pillars/build_climate_units.py` (`make climate`) writes `climate_units.json`, published as `data/pillars/climate/units.json`. Whole-county units keep their published rows. The pieces take each county value times their share from the source that measures the field below the county:

| Fields | Piece share of the county from |
|---|---|
| eal, eal_⟨hazard⟩ (18) · bval | FEMA National Risk Index (December 2025) census tracts: expected annual loss in total and by hazard · building plus agriculture value (the county figures are sums of the same tracts) |
| risk_w, sovi_w, resl_w, nri_p | tract population: the scores are national percentiles of counties, so a piece takes its county's (tract percentiles are on another scale; rescaled, they ran past 100) |
| jul_w, jan_w, warm_w | NOAA nClimGrid-monthly (5 km), sampled at the 2020 tract centres of population: the county's published value plus the piece's difference from its county on the grid (July mean maximum and January mean minimum 1991–2020; 2016–25 mean less 1991–2020) |
| pcp_w, cdd_w, hdd_w | the same grid, as a ratio to the county: annual precipitation 1991–2020; degree days (65 °F) from the monthly normals, with daily means spread normally around them (sd 6 °F) |
| cl_p, dd_p, warm_p | tract population (NRI) |
| sfha_str, nfip_sfha, nfip | proxy: NRI expected annual loss from inland and coastal flooding (NRI's flood exposure fields cover almost every building, so they cannot mark the floodplain) |
| res_str | proxy: housing units, ACS tract sums (Housing on atlas units) |
| aq_p, aqi_w, usg_w, aq_n | tract population: EPA reports the AQI by county, so pieces carry the county's; the panels count distinct monitored counties |
| ghg, ghg_pwr, ghg_n | EPA GHGRP 2023 direct point emitters placed by their coordinates in the piece polygons (one just outside goes to the nearest piece of the county it reports): emissions, power plants, facilities |
| gen, gen_ren, gen_cf | EIA-923 2025 net generation by plant at its EIA-860 2025 coordinates, in three parts each placed by its own plants: renewable, nuclear and the rest (carbon-free = renewable + nuclear; all = the three) |

Disaster declarations are made for whole counties, so a piece takes its county's; until now pieces showed none at the atlas levels. Honolulu is not on the grid, but its county file has no climate normals either (no NOAA county series for Hawaii). Two counties' non-renewable, non-nuclear generation has no placed plant and is shared by population. Net generation can be negative in a piece whose storage plants use more than they make (two pieces).

Pieces add up to their county in every field (gap 2×10⁻⁸).

**What changes:** pieces have their own climate and hazards. July highs in Los Angeles County run from 81.4 °F in the South Bay & Harbor to 98.8 °F in Santa Clarita & Antelope Valley (county 88.8 °F), and its heating degree days from 1,909 to 4,013. Wildfire loss per resident is $374 in San Diego's North County & Backcountry against $7 in Central San Diego & South Bay. Facilities sit where they are: Palo Verde puts 68 TWh in the Far West Valley, and the Ship Channel puts 44.7 Mt CO₂e of Harris County's emissions in East Harris & Bay Area.

**Not on atlas units:** air quality below the county (monitors are not placed), and Climate has no flows.

**4. Corporate Power (v19.2, 2026-11-29).** The first Function, as v1 in the adopted map. `regions/pillars/build_cpi_units.py` (`make cpi`) writes `cpi_units.json` (atlas units and the subareas of pieces), published as `data/pillars/cpi/units.json`, and `cpi_counties.json`, which replaces `data/pillars/cpi/counties.json`. Corporate Power is a ledger of 12,366 company sites, so it is placed, not allocated:

| Sites | Placed |
|---|---|
| located (their own coordinates) | in the atlas unit, and the subarea of a piece, containing them; the county file's rule moves a site whose county disagrees with its ledger CBSA or division to the nearest county inside them, and a NONMETRO site to the nearest county outside any CBSA |
| city-level (9,154 sites, three quarters of the points: a coordinate shared by 3+ companies is a city point) | in the Census place the city names (2020 Gazetteer); to the county with most of the place's jobs inside the site's CBSA and division; shared among that county's pieces and subareas by the place's jobs there (LODES 8 WAC 2024 blocks: management-of-companies jobs for headquarters roles, all jobs for regional offices and major sites). 233 city points that are not places (townships, neighbourhoods) are placed by their point. |

Fields: cp (command points), hp (headquarters and co-headquarters points), dp (each company's points credited to its headquarters sites), ss (divisional headquarters and regional sites), co (companies present: each company counts once, by its share of its sites here).

**The county file is corrected.** v19 put each city point in the county containing the point, and many city points lie off their city. Atlanta's headquarters counted in DeKalb (19.5 points; now 0.7) instead of Fulton (2.5; now 21.2), Dallas's in Collin, Denver's in Adams, Minneapolis's in Anoka, Columbus's in Delaware County, St. Louis's in St. Louis County; Philadelphia, Baltimore city, St. Louis city and Denver had no points at all. Counties are now the sums of their units (1,477 counties with points, from 1,470). The sites stay inside their CBSA and division, so the CBSA, division and CSA figures are unchanged, and the atlas's rollup check shows the same known coding gaps as before (Bend and Prineville, North Vernon, the Atlanta division).

**What changes:** Midtown & Lower Manhattan has 70.45 points, Uptown Manhattan 3.53 (keyed by management jobs, both had their shares of 73.98). Atlanta & South Fulton has 16.84. Inner Houston (15.69) and West & Southwest Houston (14.10, the Energy Corridor) hold most of Harris County's 40.70. The Metro Viewer uses the pillar's own values in pieces and subareas (estimated: city-level sites are shared by jobs).

**Not on atlas units:** the control network (HQ metro to site metro) stays at the CBSA level.

**5. Finance & Capital (v2.0, 2026-11-29).** `regions/pillars/build_finance_units.py` (`make finance`) writes `finance_units.json` (atlas units and the subareas of pieces), published as `data/pillars/finance/units.json`. Whole counties keep their published rows. The pieces take each county value times their share from the component's own source:

| Fields | Piece share of the county from |
|---|---|
| p_jobs, finjobs, alloc, fill (30%) | QCEW 2025 private NAICS 52, allocated as for Base |
| p_dep, dep_capped, dep_booked (25%) | FDIC Summary of Deposits, June 2025: each branch at its coordinates in its county's pieces (capped at $2B for dep_capped and p_dep) |
| cu_dep (in dep_capped) | NCUA, June 2026: each credit union's shares and deposits spread equally over its offices, each capped at $2B, placed by ZIP |
| p_aum, aum (25%) | SEC-registered investment advisers (IAPD compilation feed, November 2026): regulatory assets under management (Item 5F2c) at the main-office ZIP; p_aum by √ per adviser, as the points are |
| p_hq, hq_assets (20%) | FDIC active institutions: assets summed by holding company at its headquarters city (an independent bank at its own); the city's Census place goes to the county with most of its finance jobs and is shared among its pieces by them; p_hq by √ per holding company |
| pop · jobs | 2025 sub-county population · QCEW 2025 total jobs |

A ZIP is spread over its 2020 ZCTA's tracts by their finance jobs (LODES 8 WAC 2024, NAICS 52) times the share of each tract's land in the ZCTA. The Bronx and Queens publish bank headquarters assets that no Census place matches (their headquarters cities, such as Flushing, are not places), so those two counties share them by population. Subareas take their piece's values by the same placed items (jobs and population by the subarea keys). Pieces add up to their county in every field (gap 6×10⁻⁶). The finance mix (jobs by subsector) stays keyed.

**What changes:** Midtown & Lower Manhattan holds 86.59 of Manhattan's 88.64 points (adviser assets 51.82, bank headquarters 13.06); Uptown 2.05. Fairfax's North & West County (Reston & Tysons) has Capital One's McLean headquarters (2.21 of the county's 2.21 headquarters points). Chicago's Downtown & North Side holds 18.84 of Cook County's 27.88, Inner Houston 6.11 of Harris County's 11.77.

**Not on atlas units:** deposit control flows (branch to holding company), which are county to county.

**6. Tourism, Culture & Recreation (v2.0, 2026-11-29).** `regions/pillars/build_tourism_units.py` (`make tourism`) writes `tourism_units.json` (atlas units and the subareas of pieces), published as `data/pillars/tourism/units.json`. Whole counties keep their published rows. The pieces take each county value times their share from the component's source below the county:

| Fields | Piece share of the county from |
|---|---|
| p_lodge, lodge, food, fill (17.5%) | QCEW 2025 NAICS 72 jobs, allocated as for Base (QCEW has no 721 below counties) |
| p_exc, exc (17.5%) | the piece's NAICS 71 + 72 jobs above its county's benchmark rate (median jobs per resident of the county's population class) times its residents |
| p_home, home (12.5%) | ACS 2020–2024 B25004_006 (seasonal, recreational or occasional), summed from tracts (exact) |
| p_dest, visits, parkatt (17.5%) | national parks: each park's county part shared by the area of its NPS boundary in each piece (NPS Land Resources Division boundaries); small sites (the Manhattan sites, Pearl Harbor, Boston-area sites) and the 12 resort complexes at their coordinates (`regions/pillars/tourism_places.csv`); √ per destination, as the points are |
| p_out, outva, alloc (10%) | QCEW 2025 NAICS 71 jobs (the county figure is shared by 712 + 713 jobs) |
| p_cult, musrev, seats (12.5%) | museums, zoos, aquariums and botanical gardens (IRS Business Master File, NTEE A50–A57, D50, C41; 1,112 in county pieces) by ZIP, √ per institution; 97 major-league venues at their coordinates, capacity × home games (`tourism_places.csv`); the county's culture points are split into the seats half (its seats at the national points per seat) and the museums half |
| p_crea, crea, film, bcast, pub, artists (12.5%) | QCEW 2025 NAICS 51 jobs (512, 516, 5131) and 71 jobs (7115) |
| arts, j711, j712, j713 · pop · jobs | QCEW 2025 NAICS 71 · 2025 sub-county population · QCEW total jobs |

Where QCEW has no jobs for a sector in a county's pieces, the LODES allocation key for the sector is used. A ZIP is spread over its 2020 ZCTA's tracts by population and land share. The venue list matches each county's published seats within 0.5% in 39 of 41 counties; Erie (+7.6%) differs in a stadium capacity, and the v1 county file counted the Knicks' Madison Square Garden seats (812,292) in Kings County, not New York County (corrected 2026-11-30, below). Pieces add up to their county in every field (gap 1×10⁻⁵). The activity mix stays keyed. Subareas of the counties kept whole as one piece are placed the same way (Finance's are too, from 2026-11-29).

**What changes:** West Orange & Tourist Corridor holds 25.27 of Orange County, FL's 29.01 points (Walt Disney World, Universal and SeaWorld; visitor-serving excess 8.57). In Los Angeles, East Valley, Burbank & Glendale has 12.70 (creative industries 10.03, Universal Studios Hollywood), Westside 7.62 and Downtown, Hollywood & Wilshire 6.55 (culture 2.90). The Strip & Southwest Valley holds 13.35 of Clark County's 21.65; Lake Mead's points go to Henderson & East Valley.

**Not on atlas units:** air visitor flows, which are airport to airport.

*County file correction (v1.0.1, 2026-11-30).* Placing venues in the new subareas showed venues counted in the wrong county in the v1 county file: Oracle Park and Chase Center (4,088,435 seats per season) in Marin, with none in San Francisco; the Red Bulls' Sports Illustrated Stadium in Harrison (25,000 × 17) in Essex, with the Prudential Center; and the Knicks' games at Madison Square Garden (19,812 × 41) in Kings, with the Barclays Center. `regions/pillars/fix_tourism_counties.py` (run first by `make tourism`) moves those seats, and the culture points they carry (seats × 1,000 × 0.125 × 0.5 ÷ national seats), to San Francisco (+1.533 points, 9.18 to 10.71), Hudson (+0.159, 1.03 to 1.18) and New York County (+0.305); Marin falls from 4.00 to 2.47, Essex from 1.17 to 1.01 and Kings by 0.305 to 3.06. The national total is unchanged, and the original file stays published as `counties_v1.json`. Every other county with seats has a major-league venue (63 counties checked).

**7. Industrial & Energy (v2.0, 2026-11-29).** `regions/pillars/build_industrial_units.py` (`make industrial`) writes `industrial_units.json` (atlas units and the subareas of pieces), published as `data/pillars/industrial/units.json`. It keeps the v1 components. The adopted map's changes to them wait: pharma and medical devices (3254/3391) move to Health Care, so they leave Industrial when Health Care is rebuilt, and clean energy becomes a build-out measure at 10% or less, which needs a choice of the other weights. Whole counties keep their published rows. The pieces take each county value times their share from the component's source below the county:

| Fields | Piece share of the county from |
|---|---|
| p_mjobs, mjobs, alloc, fill (22.5%) | QCEW 2025 NAICS 31–33 jobs, allocated as for Base |
| p_mgdp, mgdp (22.5%) | BEA CAGDP2 2025 manufacturing GDP (2024 before 2026-12-02), allocated by industry as for Base |
| p_ag, ag_rec (12.5%) | BEA agriculture GDP (farm cash receipts have no source below the county) |
| p_ext, xgdp · minjobs (12.5%) | BEA mining GDP · QCEW NAICS 21 jobs |
| p_gen, gen_mwh (7.5%) | EIA-923 2025 net generation by plant (negative set to zero) at the EIA-860 2025 plant coordinates; √ per plant |
| p_ref, ref_bcd (7.5%) | the county file's 124 refineries at their site town (2020 Gazetteer place; the two Wilmington, CA sites by hand); √ per refinery |
| p_clean, clean_mw, wind_mw, solar_mw, batt_mw, build_mw (15%) | EIA-860 2025 wind, solar, battery and geothermal generators, operating or under construction, at the plant coordinates; √ per plant |
| pop · jobs | 2025 sub-county population · QCEW total jobs |

A plant goes to the piece containing its coordinates (the nearest piece of the county it reports, if its point falls just outside). Where a source has nothing in a county's pieces, the sector's allocation key is used, then population. Pieces add up to their county in every field (gap 5×10⁻⁵). The manufacturing structure (3-digit industries) stays keyed.

**What changes:** Harris County's refining sits in East Harris & Bay Area (Baytown, Deer Park, Pasadena, Channelview: 3.54 refining points of the county's 5.01), which has 7.21 of its 23.55 points. Los Angeles's refineries (El Segundo, Carson, Torrance, Wilmington) put South Bay & Harbor at 6.67 of the county's 18.05. Riverside's Coachella Valley & Desert holds 2.13 of its 2.46 clean-energy points.

**Not on atlas units:** power plant control flows (operator to plant), which are county to county.

**8. Public Sector & Institutions (v2.0, 2026-11-29; Government & Defense in the adopted map).** `regions/pillars/build_public_units.py` (`make public`) writes `public_units.json` (atlas units and the subareas of pieces), published as `data/pillars/public/units.json`. It keeps the v1 components. The adopted map's changes wait: state universities and university grants move to Universities & Research, state hospitals leave state government, and SBIR and lab-operator contracts leave contracts. Whole counties keep their published rows. The pieces take each county value times their share from the component's source below the county:

| Fields | Piece share of the county from |
|---|---|
| p_fed, fedjobs, postal (25%) | QCEW 2025 federal jobs (ownership 1), allocated with the government keys as for Base |
| p_mil, mil (20%) | ACS 2020–2024 B23025_006 armed forces, summed from tracts (exact) |
| p_state, statejobs, fill (15%) · localjobs | QCEW 2025 state (ownership 2) · local (ownership 3) jobs, allocated as for Base |
| p_con, contracts (20%) | USAspending FY2025 contract obligations (A–D, NAICS 524114 out) by place of performance, queried for each county by 119th congressional district; each county-district part spread over its tracts by professional-services jobs (LODES 8 WAC 2024, NAICS 54) |
| p_gra, grants (10%) | USAspending FY2025 project grants and cooperative agreements to higher-education and nonprofit recipients, the same way, by education jobs (NAICS 61) |
| p_lab, labrd (10%) | the county file's FFRDCs at their sites (`regions/pillars/public_labs.csv`); √ per lab |
| pop · jobs, alloc | 2025 sub-county population · QCEW total jobs |

Tracts go to districts by their 2020 centre of population (TIGERweb 119th Congressional Districts). Obligations with no district (most of the unmatched: $4.0B of grants, $0.5B of contracts), or with a district that holds none of the county's tract centres, are spread over the whole county by the same jobs. The placed contracts reproduce the county file's totals (Fairfax $43,685M against $43,674M). Connecticut's Capitol region takes the Hartford and Tolland County figures USAspending still reports, restricted to its tracts. Pieces add up to their county in every field (gap 1×10⁻⁵). The government employment mix stays keyed.

**What changes:** Fairfax's North & West County (Reston & Tysons) holds 19.56 of the county's 25.97 points: MITRE's McLean labs (8.10) and 9.67 of the 12.67 contract points. Fort Worth has 6.86 of Tarrant County's 10.09 contract points (Lockheed Martin), and Alameda's Hayward, Fremont & Tri-Valley the Livermore labs (6.21 lab points).

**Not on atlas units:** contract flows (contractor county to place of performance), which are county to county.

**9. Health & Life Sciences (v2.0, 2026-11-29; Health Care in the adopted map).** `regions/pillars/build_health_units.py` (`make health`) writes `health_units.json` (atlas units and the subareas of pieces), published as `data/pillars/health/units.json`. It keeps the v1 components (decided 2026-11-29): the adopted redesign around regional service (health jobs above the size-class median, non-resident Medicare stays), NIH's move to Universities & Research, and the moves out of Industrial and Public Sector follow later as one step, so nothing is dropped or counted twice in between. Whole counties keep their published rows. The pieces take each county value times their share from the component's source below the county:

| Fields | Piece share of the county from |
|---|---|
| p_care, carejobs, hospjobs, fill (25%) | QCEW 2025 NAICS 62 jobs, allocated as for Base |
| p_hosp, beds, tbeds, majteach (15%) | the county file's hospitals (CMS Provider of Services, Q3 2026) at their ZIP code (CMS Provider of Services file Q2 2025, matched by name within the county: 545 of the 551 hospitals in county pieces; unique single-address ZIPs such as the Cleveland Clinic's 44195 mapped by hand to the ZCTA they sit in; the 6 unmatched by the county's health care jobs key) |
| p_nih, nih (25%) | USAspending FY2025 NIH project grants and cooperative agreements by place of performance, for the county by 119th congressional district, spread over each county-district part's tracts by health care and education jobs (LODES 8 WAC 2024, NAICS 61, 62) |
| p_ls, lsjobs, pharma, devices, biotech (20%) | QCEW 2025 NAICS 31–33 (pharma, devices) and 54 (biotech R&D) jobs, allocated as for Base (QCEW has no 4- or 6-digit detail below counties) |
| p_phys, phys (15%) | CMS Doctors and Clinicians National Downloadable File (October 2026): MDs and DOs, each counted once and split equally across their practice ZIP codes |
| pop · jobs, alloc | 2025 sub-county population · QCEW total jobs |

A ZIP is spread over its 2020 ZCTA's tracts by health care jobs (LODES, NAICS 62) times the share of each tract's land in the ZCTA. Pieces add up to their county in every field (gap 2×10⁻⁵). The health mix (subsectors) stays keyed.

**What changes:** Uptown Manhattan (Columbia, Mount Sinai) holds 16.12 of Manhattan's 26.30 points, 11.60 of them NIH research. Inner Houston (the Texas Medical Center) has 10.23 of Harris County's 17.21, and Cleveland & Eastern Suburbs (the Cleveland Clinic, University Hospitals) 6.52 of Cuyahoga's 7.35.

**Not on atlas units:** patient flows (Medicare inpatient cases, home ZIP to hospital), which the atlas shows county to county.

**10. Labor Market (v2.0, 2026-11-29; Talent in the adopted map).** `regions/pillars/build_labor_units.py` (`make labor`) writes `labor_units.json` (atlas units and the subareas of pieces), published as `data/pillars/labor/units.json`. It keeps the v1 components, as decided for Health: the regroup into Talent (employment and wage mass to Base) follows later as one step. Its sector structure and commuting flows already moved to Base. Whole counties keep their published rows. The pieces take each county value times their share from the component's source below the county:

| Fields | Piece share of the county from |
|---|---|
| p_emp, emp · p_wages, wages (18% each) | QCEW 2025 total jobs · wages, allocated sector by sector as for Base (the same piece jobs as Base's) |
| p_ba25, ba25 (18%) | ACS 2020–2024 adults 25+ with a bachelor's or higher, summed from tracts (exact) |
| p_skilled, skilled, alloc (18%) | OEWS has no areas below metros: jobs earning more than $3,333 a month at the workplace (LODES 8 WAC 2024, CE03) |
| p_dyn, dyn_h, dyn_g, fill (18%) | QWI has no areas below counties: private jobs at firms aged 0–5 at the workplace (LODES 8 WAC 2024, JT02, CFA01–03) |
| p_hied, enr, deg, hejobs, online (10%) | each degree-granting institution (1,198 in county pieces) at its IPEDS coordinates (HD2024): on-campus 12-month headcount (EFFY2024 less exclusively distance students), bachelor's and higher degrees (C2024_A) scaled by the on-campus share, college jobs by on-campus headcount; p_hied a third each of the piece's shares of US enrollment, degrees and college jobs, as the pillar builds it |
| pop1664 | ACS 16+ less 65+, summed from tracts (as for Base) |

Pieces add up to their county in every field (gap 4×10⁻⁶).

**What changes:** Midtown & Lower Manhattan holds 15.77 of Manhattan's 19.98 points (wages 6.15), Uptown 4.21 (higher education 1.10: Columbia, City College). North County & East San Jose has 6.65 of Santa Clara County's 10.80, with twice the south's skilled-occupation points (1.46 against 0.73). Tempe, Chandler & Gilbert (ASU) leads Maricopa's higher education (0.73 of its 1.26 points).

**Not on atlas units:** commuting flows (now Base's), which are county to county.

**11. Technology & Innovation (v2.0, 2026-11-29; Innovation & Venture in the adopted map).** `regions/pillars/build_innovation_units.py` (`make innovation`) writes `innovation_units.json` (atlas units and the subareas of pieces), published as `data/pillars/innovation/units.json`. It keeps the v1 components; the regroup (the tech workforce to Talent) follows later as one step. Whole counties keep their published rows. The pieces take each county value times their share from the component's source below the county:

| Fields | Piece share of the county from |
|---|---|
| p_inv, patents (25%) | PatentsView granted utility patents 2021–2025 (USPTO Open Data Portal), each split equally among its inventors, in the county PatentsView codes. Inventor locations are city points, so each goes to the Census place its city names and is shared among the county's pieces and subareas by the place's workers with a bachelor's or higher by home block (LODES 8 RAC 2024, CD04); a city that is not a Census place is placed by its point (the nearest piece of its county if it falls in water). The placed patents reproduce every split county's total (Santa Clara 70,528). |
| p_res, rd, rd_raw, nih_np (25%) | 80%: the county file's HERD FY2024 institutions at their IPEDS coordinates (240 in county pieces; 17 placed by hand where the best name match within the county is another institution, such as Scripps Research and the University at Buffalo; Cold Spring Harbor Laboratory not placed), √ per institution; 20%: USAspending FY2025 NIH grants to non-university nonprofits by 119th congressional district within the county, spread by health care jobs |
| p_tech, tech, alloc (20%) | OEWS has no areas below metros: information and professional-services jobs at the workplace (LODES 8 WAC 2024, NAICS 51 and 54) |
| p_form, apps (15%) | no source below the county: the establishments allocation key (still keyed) |
| p_cap, sbir · formd, formd_raw (15%) | half SBIR/STTR awards 2019–2023 (SBIR.gov award file) at the company ZIP, spread by professional-services jobs · half Form D, which stays keyed (EDGAR asks automated clients for a contact address) |
| jobs, fill | QCEW 2025 total jobs, allocated as for Base |

Pieces add up to their county in every field (gap 3×10⁻⁷). The technology classes stay keyed.

**What changes:** North County & East San Jose holds 25.83 of Santa Clara County's 38.51 points (invention 14.91), Cambridge's Inner Core 16.91 of Middlesex's 25.13, and La Jolla, Mira Mesa & Poway 13.81 of San Diego's 25.25 (Scripps Research placed by hand on 2026-11-29; it had matched a Palomar school). In King County the Eastside's inventors (5.21) and Seattle's research (4.65, the University of Washington) now sit apart.

**Not on atlas units:** patent flows (assignee to inventors) and co-invention, which are county to county.

**12. Infrastructure & Logistics (v2.0, 2026-11-29; the last pillar rebuilt).** `regions/pillars/build_infrastructure_units.py` (`make infrastructure`) writes `infrastructure_units.json` (atlas units and the subareas of pieces), published as `data/pillars/infrastructure/units.json`. It keeps the v1 components. Whole counties keep their published rows. The pieces take each county value times their share from the component's source below the county:

| Fields | Piece share of the county from |
|---|---|
| p_air, enpl (17.5%) · p_cargo, cargo_lbs (10%) | the county file's FAA CY2025 airports (188 in county pieces) at their FAA AIS points, joined on the location identifier; √ per airport for the points, as the pillar builds them |
| p_frt, frt_ktons, frt_val (17.5%) | QCEW 2025 goods-handling jobs (NAICS 21, 31–33, 42, 48–49), the key that shares FAF zones to counties |
| p_port, port_tons, port_teu (15%) | the county file's USACE port areas at terminal points placed by hand (`regions/pillars/infrastructure_ports.csv`, 28 port entries in county pieces; a port with several points, such as the Houston Ship Channel's five, is split equally); p_port half √ tons, half √ TEUs per port |
| p_log, logjobs, fill (15%) | QCEW 2025 transportation and warehousing jobs (NAICS 48–49: the piece files have no cells for 484, 488, 492 and 493) |
| p_transit, upt, pmt (10%) | ACS 2020–2024 resident transit commuters (B08301_010), summed from tracts |
| p_dig (15%) · bbhh, hh · mw | broadband half: ACS housing units (B25001), summed from tracts, so the 1,000/100 Mbps share stays the county's (FCC BDC location files need an account) · power half: EIA-860 2025 operable generators without storage (BA, PS, FW, CE, ES), nameplate MW at the plant coordinates, √ per plant |
| m5g, area | 2020 tract land area |
| pop, jobs · alloc | 2025 sub-county population; QCEW 2025 total jobs · p_frt + p_transit |

Pieces add up to their county in every field (gap 3×10⁻⁵). The freight-mode classes stay keyed.

**What changes:** South Bay & Harbor holds 10.72 of Los Angeles County's 38.16 points (the Port of Los Angeles 8.32) and Long Beach, Lakewood & Norwalk 9.82 (its port 7.72); Westside has LAX (2.74 air, 2.44 cargo). East Harris & Bay Area holds 9.76 of Harris's 23.41 (ports 6.21) and Northeast Harris 7.47 (Bush Intercontinental). O'Hare's piece holds 7.80 of Cook's 18.95; Downtown & North Side leads its transit (1.95). In Queens, JFK's South Queens & the Rockaways (8.69) and LaGuardia's Western Queens (7.25) now sit apart.

**Not on atlas units:** air passenger and freight flows, which are airport to airport and FAF zone to zone.

With Infrastructure, every scored pillar is on atlas units; the composite and the indices combine the rebuilt pillars. The adopted regroup (Universities & Research, Talent and the moves between Industrial, Public Sector and Health) follows as one step.

**13. Universities & Research (v1.0, 2026-11-29; new, Capacities).** `regions/pillars/build_research.py` (`make research`) writes the county file, its detail and the atlas-unit file at once (`research_counties.json`, `research_detail.json`, `research_units.json`; published as `data/pillars/research/counties.json`, `detail.json` and `units.json`). `regions/pillars/validate_research.py` gives the CBSA checks in the registry. The components are the adopted ones, shown before the regroup:

| Component (weight) | Fields | County source | Pieces |
|---|---|---|---|
| University R&D (45%) | p_rd, rd, rd_raw, inst | NSF HERD FY2024, the 906 institutions of Innovation's county file, √ per institution rescaled to the national total | each institution at its IPEDS campus coordinates (as Innovation; Cold Spring Harbor Laboratory by population) |
| Nonprofit research (20%) | p_np, np, nih, np_oth | USAspending FY2025 grants to non-university nonprofits: NIH to nonprofits (Innovation's values, $5.09B), plus the research programs of NSF (all), NASA, DOE, DoD, NOAA, NIST, USDA NIFA and AHRQ, by assistance listing ($2.46B to 382 recipients) | NIH as Innovation's atlas-unit file places it (by congressional district); the others at the recipient's address ZIP |
| Higher education (35%) | p_he, hejobs | QCEW 2025 college and university jobs (NAICS 6112 + 6113, all ownerships), Labor's county values | as Labor's atlas-unit file places them (IPEDS campuses) |
| Context | enr, pop, jobs | IPEDS on-campus students (Labor); population; QCEW jobs | Labor's and Base's atlas-unit files |

**Recipient classification.** Agencies label recipient types inconsistently: NSF and DoD mark no awards as nonprofit, and NASA marks universities as nonprofits. So every recipient of $100k+ in the non-NIH programs is classified by its own registration (USAspending recipient profile): kept if nonprofit and neither higher education nor government. Universities and their research arms (Georgia Tech Research Corp, Texas A&M Research Foundation) are left out by name, since HERD counts them; consortia such as UCAR, AURA, AUI and USRA are kept. Recipients of $5M+ are placed by place of performance, county by county; what that leaves out (such as AURA's telescopes in Chile, $70M in all) is not placed. Smaller recipients are placed at their address.

**Structure:** the effective number of research institutions (HERD R&D by institution, inverse Herfindahl). HERD's field detail would be better, but the NSF data portal is not reachable from the build. **Flows:** none yet (student origins from IPEDS residence data, or co-authorship, are candidates).

**Checks (925 CBSAs):** ρ = 0.73 with population and 0.54 with Corporate Power; log R² 0.61, elasticity 1.32, so research concentrates in large metros more than population does. Moving any weight by ±50% moves top-25 metros by at most 6 places (median 1). The leaders are Boston (67.5; its hospital research institutes hold 16% of US nonprofit research), New York (64.1), Los Angeles, Washington and Chicago; Boulder (UCAR, NOAA and NIST partners) is 15th.

**Overlaps until the regroup:** HERD is also in Innovation's research component, NIH grants in Health's medical research and college jobs in Labor's higher education. The Composite gives this pillar a default weight of 0 until the regroup removes them there.

**Pieces:** Uptown Manhattan (Columbia, Mount Sinai, Rockefeller, City College) holds 18.2 of Manhattan's 33.2 points; Inner Houston (Rice, the Texas Medical Center) 14.3 of Harris's 16.6; Cambridge's Inner Core 17.4 of Middlesex's 20.1; Seattle & Shoreline 15.1 of King's 17.1 (Fred Hutch and the University of Washington). Pieces add up to their county in every field (gap 5×10⁻⁷). One limitation comes from Labor's placement: a multi-campus college sits at its single IPEDS address (Collin College's college jobs are all in North Collin).

**14. The regroup (v3.0, 2026-11-29).** `regions/pillars/build_regroup.py` (`make regroup`) rebuilds six pillars with the adopted components, for counties and atlas units at once, writing `regions/pillars/regroup/<id>_counties.json` and `<id>_units.json` (published as each pillar's `counties.json` and `units.json`; the v1 county files stay published as `counties_v1.json`, and the per-pillar unit builders above now read those). Ids and links are unchanged; the display names follow the adopted map. Decisions taken with it: Health Care weights 30/30/15/25; other pillars keep their remaining v1 weights in proportion; Outcomes & Opportunity later (built 2026-11-30, section 15); ids kept.

| Pillar (id) | Components and weights | What changed |
|---|---|---|
| Talent (`labor`) | bachelor's+ adults, skilled occupations, dynamism: a third each | employment and wage mass to Base, higher education to Universities & Research; skilled occupations already cover all six OEWS groups |
| Innovation & Venture (`innovation`) | invention 45, formation 27.5, risk capital 27.5 | research to Universities & Research, tech workforce to Talent |
| Infrastructure (`infrastructure`) | air 18.9, cargo 10.8, freight 18.9, ports 16.2, logistics 16.2, transit 10.8, broadband 8.1 | generating capacity out (one power measure in Industrial); broadband at its v1 7.5% share, rescaled; FAF zones shared to counties by private NAICS 42 and 48–49 jobs only |
| Industrial & Energy (`industrial`) | manufacturing jobs 22.5 and output 22.5, agriculture 12.5, extraction 12.5, net generation 12.5, refining 7.5, clean-energy build-out 10 | pharmaceuticals and medical devices (3254, 3391) to Health Care, output reduced by their share of manufacturing jobs; clean energy as build-out: capacity in service since 2021 or under construction (EIA-860 2025; 282 GW at 4,855 plants), √ per plant |
| Government & Defense (`public`) | federal civilian 27.8, military 22.2, state government 16.7, contracts 22.2, labs 11.1 | grants to Universities & Research; state government less state 6112, 6113 and 622 (QCEW 2025; 712 suppressed county cells filled from the state remainder by college jobs and hospital beds); contracts less $35.5B to 25 FFRDC operators (exact registered names and recipient IDs, by place of performance; Fermilab's outgoing and incoming operators netted). SBIR/STTR contract actions cannot be identified in USAspending and stay in (about 0.3%) |
| Health Care (`health`) | regional health jobs 30, non-resident Medicare stays 30, physicians 15, life sciences 25 | regional health jobs: care jobs above the median rate per resident of counties in the same size class (<50k, 50k–250k, 250k–1M, 1M+: 19.3, 32.3, 43.9, 52.3 per 1,000); non-resident stays: Medicare inpatient cases at the county's hospitals (CMS Hospital Service Area File 2025, hospitals by their Provider of Services ZIP) by patients whose ZIP lies outside the county (suppressed cells of 1–10 counted as 3); NIH to Universities & Research; beds become context |

**Atlas units.** Whole counties keep their county rows. Pieces and subareas take each county value times their share: unchanged fields by their v2.0 unit values; new fields from placed sources (the QCEW piece file for the freight key; Health's unit file for pharma and devices; build-out plants at their coordinates; state colleges and hospitals by Labor's college jobs and Health's hospital jobs; operator contracts at their labs; regional health jobs from each area's own jobs and residents against its county's size-class median; Medicare stays at the hospitals' ZIP codes). Pieces add up to their county in every field (gap under 5×10⁻⁷).

**Size-adjusted measure.** Every point pillar shows (points + 0.1) ÷ (expected points + 0.1), the expected value from a fit of log(points + 0.1) on log population across the 925 CBSAs (computed in the viewer at every level). It is the headline, shown first, for Talent and Health Care. The adopted rule used +1, but most CBSAs have under one point, so +1 flattened the fit (slope about 0.4 against elasticities of 1.1–1.3) and left most of the size effect in; 0.1 was chosen on 2026-11-29.

**Checks (925 CBSAs):**

| Pillar | ρ population | log R² | Elasticity | Largest top-25 shift (±50% weight) | Leaders |
|---|---|---|---|---|---|
| Talent | 0.97 | 0.82 | 1.11 | 3 | New York, Los Angeles, Chicago, Dallas, Washington |
| Innovation & Venture | 0.92 | 0.67 | 1.26 | 5 | San Francisco, New York, San Jose, Boston, Los Angeles |
| Infrastructure | 0.83 | 0.72 | 1.15 | 14 | New York, Los Angeles, Houston, Chicago, Miami |
| Industrial & Energy | 0.69 | 0.63 | 0.72 | 18 | Houston, Los Angeles, Chicago, New York, Dallas |
| Government & Defense | 0.79 | 0.59 | 1.20 | 19 | Washington, Virginia Beach, Dallas, Los Angeles, San Diego |
| Health Care | 0.83 | 0.76 | 1.15 | 10 | New York, Boston, Philadelphia, Chicago, Los Angeles |

Size-adjusted leaders: Talent New York, San Jose, San Francisco, Washington, Boston among large metros (Nantucket and Los Alamos overall); Health Care Durham, Boston, Indianapolis, New York (Rochester, MN overall).

**Caveats.** Non-resident stays are counted against the county, so stays from neighbouring counties of the same metro count (Manhattan hospitals treat the other boroughs); regional health jobs include home care where it is a large employer (Brooklyn). Talent's type still uses the sector mix and its view keeps commuting flows, both adopted for Base. The Composite's metro profiles were clustered on the v1 pillars and are kept as descriptions. Universities & Research is now counted once and takes a Composite default weight of 1.

**15. Outcomes & Opportunity (v2.0, 2026-11-30; Outcomes layer).** `regions/pillars/build_outcomes.py` (`make outcomes`) writes `outcomes_counties.json` and `outcomes_units.json` (atlas units and all 1,278 subareas), published as `data/pillars/indices/counties.json` and `units.json`. The Cross-Pillar Indices view becomes this pillar: id `indices` kept, as in the regroup, display name Outcomes & Opportunity. It is a layer of rates and medians, never points, and adds nothing to the Composite.

*Measures.* Every field is a numerator or a denominator (or a weight and a weighted sum), so every county, CBSA, division, CSA and atlas area is computed by adding rows and dividing (the `weighted_mean` rule).

| Measure | Definition | Source |
|---|---|---|
| Real median household income | median household income ÷ regional price parity | Housing & Demographics (ACS 2020–24), Economic Base (BEA RPP 2024) |
| Real income per resident | personal income per resident ÷ RPP | Economic Base (BEA 2025 income, 2024 RPP) |
| Poverty, child poverty | residents, and children under 18, below the poverty line | ACS B17001 |
| Transfer share of income | transfer receipts ÷ personal income | BEA CAINC4 2024 (combined Virginia areas shared at the combined area's share) |
| Prime-age employment | employed 25–54, armed forces included, ÷ residents 25–54 | ACS B23001 |
| Participation, unemployment, bachelor's+ | as in the indicators | ACS B23025, B15003 |
| Life expectancy at birth | years | County Health Rankings & Roadmaps, March 2026 supplement (v147: NCHS 2021–2023); tract pattern from CDC USALEEP 2010–2015 |
| Upward mobility | mean household income rank (0–100) at 31–37 of children whose parents were at the 25th percentile, by where they grew up | Opportunity Atlas, kfr_pooled_pooled_p25, 1978–83 birth cohorts |
| Uninsured, rent burden | as in the indicators | ACS B27010, B25070 |
| Cross-pillar indices | real average pay, pay ÷ rent, rent share; talent attraction, resilience, growth pattern, concentration risk; megaregions | computed in the viewer from the other pillars (unchanged from v1.0) |

*Below the county* (`regions/atlas/outcome_sources.py`). ACS counts are tract sums. Life expectancy and mobility are published for 2010 tracts (older vintages) and for counties; each 2020 tract takes the mean of the 2010 tracts it overlaps (Census tract relationship file: shared land for life expectancy; residents in the overlap for mobility, whose children counted are shared the same way). Each tract is then shifted by its county's offset (the published county figure less the weighted mean of its tracts), so every whole county reproduces its published figure exactly (all 3,058 CHR counties checked, gap under 3×10⁻⁷). Tracts without a tract estimate take the county figure (all of Maine and Wisconsin for life expectancy); counties without a county figure take their state's offset. Connecticut's planning regions, which CHR does not report, are built from their tracts. The 21 small counties with neither estimate (11,900 residents) have no life expectancy and no weight in larger areas. Review fixes (2026-11-30):
- **Life expectancy:** a CHR county figure above 90 years, or with a 95% interval wider than 10 years, is not used (21 counties; Oliver ND was 108, interval 79–137). Such a county takes its tracts' pattern and its state's offset (Oliver now 82.9).
- **Mobility:** tracts in counties renamed since 2010 are re-coded to the 2010 codes of the tract relationship file. Before this fix, Oglala Lakota (46102, formerly 46113) and Kusilvak (02158, formerly 02270) had almost no children counted, and so almost no weight. They now count 1,388 and 841 children, with mobility ranks of 24.8 and 21.6. A tract estimate whose children count is suppressed is kept and weighted at the national ratio of children per resident (0.103). So is a 2020 tract with no 2010 overlap.
- **BEA combined areas:** the subareas of Prince William County, VA (combined with Manassas and Manassas Park in BEA's files) had each taken the county's whole personal income and transfers. The county's shared figures now go to them by 2025 residents, and they add up to it.
- **ACS gaps:** Suffolk County, NY tracts missing from the ACS files are filled from the county remainder (`docs/specs/allocation-keys.md`, ACS gaps).

*In the registry.* Four measures join `measures.yaml` (50 indicators): `child_poverty_rate`, `prime_age_employment` (tiers official/derived), `life_expectancy` and `upward_mobility` (official/estimated), so they appear in the Metro Viewer's profiles with every other indicator.

*National values (2020–24 ACS unless stated).* Prime-age employment 79.5%; poverty 12.5%, children 16.1%; life expectancy 77.7 years; mobility rank 40.8; transfers 18.3% of personal income. Subareas add up to their parents within 8×10⁻⁸.

*Added 2026-12-01.* The pillar file carries the components of nine more measures:
- the 16 income brackets and aggregate household income, from which the viewer computes the Gini index of any area (as `build_indicators.py` does);
- households under $25,000 and at $200,000+;
- adults with CDC PLACES estimates and adults × prevalence for six health measures;
- residents by settlement type.

The Outcomes map offers all nine, plus settlement type as a category. Large counts are stored as whole numbers, which keeps the unit file at 1.7 MB.

*Caveats.* Mobility describes children who grew up in an area in the 1980s and 1990s, not today's residents, and tract estimates are noisy (the county shift keeps the totals right). The life expectancy pattern inside counties is a decade older than the county figures. Puerto Rico has neither measure. The index scores are percentiles among areas at one level, so county and metro scores are not comparable.

## Pillar review: first fixes (2026-12-01)

A review of every pillar (five reviewers, against the code, the published data and the app) found the arithmetic sound: every pillar adds to 1,000 points and every piece and subarea adds to its parent. The first round of fixes corrects results that were wrong or that used race.

**Race and ethnicity are not used to rank or type places** (in the pillars, typologies and indices; the Metro Viewer compares them since 2026-12-04, below).
- Outcomes' Resilience index used FEMA's social vulnerability score. That score is CDC/ATSDR's index, which includes a racial and ethnic minority theme. The index now uses a low poverty rate (ACS) in its place.
- Climate's risk score and social vulnerability score (both built on that index) are no longer map measures or ranked lists. The panel still shows them as FEMA publishes them, with a note. The map opens on expected loss.
- Housing's diversity index is shown in the panel only.
- The Metro Viewer showed race and ethnicity shares as values, with no rank and no map shading. Since 2026-12-04 it shows all eight census groups and, at the owner's decision, compares them like every other indicator, with a switch to leave them out (see below). The pillars, typologies and indices above are unchanged: none uses race or ethnicity.

**Race and ethnicity in the Metro Viewer (2026-12-04, atlas v232; comparisons atlas v233).**
- **Groups.** ACS 2020–2024 table B03002 counts every resident once: Hispanic or Latino (of any race), and, not Hispanic, White, Black, Asian, American Indian and Alaska Native, Native Hawaiian and Pacific Islander, some other race, and two or more races. The atlas had the first four; the other four joined (`share_nh_aian`, `share_nh_nhpi`, `share_nh_other`, `share_nh_two` in `measures.yaml`), so the eight shares add to 100% in every area. All are summed from tracts like the other ACS rates, and community areas carry the usual reliability flags (small groups in small areas are often flagged).
- **Profile.** The shares have their own section with a stacked composition bar (one colour per group, labelled with its share) and the metro, US and rank columns.
- **Compared like the other indicators (v233), while "Compare by race and ethnicity" is on.** The switch sits in the race and ethnicity section and under "most similar areas". It is on by default and remembered per browser.
  - **Ranks:** among all areas of the level, highest first, as for every indicator; community areas' ranks among all 8,690 come from the build.
  - **Map shading:** the four Scale options (national classes, all metros, similar size, this metro), as for any rate.
  - **Most similar areas:** the Overall and People and housing sets add the Hispanic, White, Black and Asian shares. The smaller groups stay out because they are too uncertain in small areas: American Indian and Alaska Native, Native Hawaiian and Pacific Islander and some other race are unreliable in nearly every community area, and two or more races needs care or is unreliable in nearly nine in ten. Economy and Outcomes and health have no race shares. The community build stores both versions (`overall_r`, `people_r`).
- **With the switch off** (v232's behaviour): no rank; the map uses seven fixed bands, the same for every area, level and metro (0–1%, 1–5%, 5–10%, 10–25%, 25–50%, 50–75%, 75–100% of residents), with the Scale buttons hidden; and the peer sets leave race out.
- **Never used:** no typology, index, pillar score or community-area grouping uses race or ethnicity.

**Double counts removed.**
- Universities & Research, nonprofit research, now leaves out:
  - the operators of NSF's federally funded research centres (UCAR, AURA, AUI). Their labs (NCAR, NOIRLab, NSO, NRAO) already count in Government & Defense as FFRDC R&D.
  - research institutes that report to HERD (Woods Hole, Scripps Research, Cold Spring Harbor, Van Andel and others), NIH grants included. Sloan Kettering and Stowers stay, because HERD covers only their graduate schools.
  - pass-through manufacturing institutes (BioMADE, NCDMM, FlexTech, AIChE, SEMI), the Tribal Energy Consortium and two electric cooperatives.
  - In all, $1.15B of $7.7B. Woods Hole's university R&D moves from Dukes County (where ZIP 02543 put it) to Barnstable. Boulder falls from 11.3 to 6.3 points and Tucson from 6.1 to 3.8; Boston rises, as the remaining nonprofit research is concentrated there.
- Industrial & Energy (v3.1): refining comes out of manufacturing GDP, since refinery capacity is its own component. Each county's refining value added is the national share of manufacturing (BEA, 2024: $174.8B of $2,882.5B) spread by distillation capacity, and inside split counties it is taken out where the refineries are.

**Methods corrected.**
- Industrial & Energy: net generation counts in proportion to MWh. The square root per plant had left the largest nuclear stations near zero: Vogtle had 0.85% of US generation and 0.24 of 125 points, and has 1.17 points now.
- Government & Defense (v3.1): QCEW withholds state college, university and hospital jobs in many counties.
  - Those jobs used to be placed by enrollment and all hospital beds, which left most of the big state universities in "state government". They are now placed by employees of public institutions (IPEDS fall 2023 staff: 4-year for 6113, 2-year for 6112) and beds of state-run hospitals (CMS).
  - Where a state withholds its state-hospital total (Michigan), its state-owned health care total (NAICS 62) stands in.
  - Washtenaw's remaining state jobs fall from 51,300 to 26,900 (its university hospital is recorded by CMS as nonprofit and cannot be separated), Johnson County, IA from 22,800 to 1,300, and Centre County, PA from 12,000 to 2,300.
- Innovation & Venture (v3.1): business applications above 50 per 1,000 residents (the 99.5th percentile) come mostly from companies formed through registered agents.
  - They are capped at 50 per 1,000, and Form D capital is cut by the same factor: 11 counties, 79,081 applications.
  - Sheridan, WY had 1,438 applications per 1,000 residents and falls from 2.61 to 0.17 points. Kent, DE (128) and Laramie, WY (145) are also capped.
- Regions: Los Angeles County is whole by default. Split, Riverside (4.8M) outranked every LA piece, so the default hierarchy sent Southern California to Phoenix.

**Smaller fixes.**
- Metro Viewer subareas: QCEW and BEA figures are the parent's, shared by allocation keys, so they are now greyed, marked "keyed", not ranked and left out of peers. A new measure, household income per resident from ACS aggregate income, gives subareas a measured income: East Harlem shows $35,391 against the keyed $92,091 per capita personal income.
- Tied values show their rank with "=".
- Infrastructure's reliability note now names transit as modelled, not freight: Brooklyn's 91% was all transit.
- Tourism's culture component description names the IRS Business Master File, not IMLS 2018.
- Ranked lists of rates use a floor of total residents, not residents aged 16–64. The old floor dropped retiree resorts such as Naples and Atlantic City from the intensity lists.

## Pillar review: method rebuilds (2026-12-01)

The second round of the pillar review changes methods where the review found that a measure rewarded the wrong thing.

**Size-adjusted measure.** The expected points for an area's population now come from a fit on CBSAs of 100,000+ only, on log points: (points + 0.1) ÷ (expected + 0.1). Small places no longer pull the curve, and the result tracks size far less (Talent's median for 1M+ metros is 0.98). Checked again in step 7: the rank correlation of the size-adjusted measure with population runs from −0.20 (Finance) to +0.16 (Health Care) across all CBSAs, and from +0.10 to +0.40 (Talent) among the CBSAs of 100k+ that set the fit; it is not zero in every pillar, as first written. Where a pillar's slope is well above 1 (Corporate Power), the largest metros fall below their expected points.

**Universities & Research (2.0): dollar parity.** University R&D and nonprofit research share 65% of the weight in proportion to their national dollars, each institution or recipient counting as √dollars (now about 54% and 11%). Under the fixed 45/20 split a nonprofit research dollar counted about eight times a university dollar, which favoured hospitals run as independent nonprofits. Suffolk (Boston) 49.0 to 20.1 points, Davidson (Nashville) 16.2 to 7.7, King (Seattle) 18.8 to 12.2; Manhattan, Harris and San Diego change little.

**Health Care (3.1): regional stays and a smooth benchmark.**
- A Medicare stay counts as regional when the patient's home ZIP lies 50 km or more from the hospital's (population-weighted ZIP centres), not when the patient lives outside the county: the county rule counted 54% of its volume from the hospital's own metro, 98% in Manhattan. 3.3M of 15.9M cases are regional. Manhattan 6.1 to 2.5 stay points; Olmsted (Mayo) 1.1 to 1.9; large counties with distant rural catchments (Maricopa, Los Angeles) gain.
- Regional health jobs are measured above a log-log curve of jobs per resident on population, shifted through the median county, instead of four size-class medians, so a county no longer jumps when it crosses 50k, 250k or 1M.

**Infrastructure (3.1): port complexes and transit systems.**
- The port square root is taken per port complex (USACE port areas sharing one harbour, channel entrance or joint operator: San Pedro Bay, Galveston Bay, the Sabine–Neches Waterway, the Lower Mississippi, the Northwest Seaport Alliance, the Lower Columbia, the Delaware River, San Francisco Bay, O'ahu), each port keeping its share by tons and TEUs. Los Angeles County's ports 17.3 to 13.7 points; Savannah and Charleston gain.
- Transit is √ per metro or micropolitan system (CBSA), shared to counties by trips and passenger miles, instead of linear: New York's system falls from 55% of its metro's Infrastructure points to 16% (Brooklyn 14.0 to 3.4 points). New York still leads the component.

**Tourism (counties 1.1, units 2.1): outdoor key and visitor excess.**
- The outdoor economy (BEA ORSA state totals) is shared to counties by jobs in the outdoor industries only: nature parks (712, all owners), golf (713910), skiing (713920), marinas (713930), RV parks and campgrounds (721211), recreational camps (721214) and scenic transport (487). Casinos, fitness centres and amusement parks no longer drive it (Orange County, FL 3.66 to 0.40 outdoor points). Suppressed QCEW cells are filled by establishments.
- Visitor-serving excess is measured against daytime population (residents + jobs − 0.93 × employed residents) and income: the median jobs per daytime resident of counties in the same daytime-population class, scaled by (income ÷ the class median)^0.54, the within-class elasticity among counties with below-median lodging. Restaurants serving commuters or well-off residents no longer count as visitor-serving: Manhattan 163k to 21k excess jobs, Travis 20k to 0.3k, San Francisco and Washington to 0; Clark County, NV 37k to 48k. A first try with a fitted size slope extrapolated badly from small counties (Cook's expected rate 0.084 against an actual 0.048) and was dropped.

**Composite (profiles 2.0).** The leading pillar is the one in which the area stands out most once each pillar's log shrunk intensity is standardized among the areas at that level, with a runner-up. The metro profiles are re-clustered on all ten pillars (`regions/pillars/build_profiles.py`): k = 7 brings back the seven types (Research hubs now led by Universities & Research, 2.18×), silhouette 0.30, R² 0.45 against 0.09 for six population-size groups; 117 of 925 CBSAs change type, among them Los Angeles, now a Resort and visitor economy through Tourism's creative industries. Subtypes are kept only where stable under resampling; Government and military centers has none. Re-clustered levels take the names of the CBSA profiles their centres match.

## Pillar review: presentation and app (2026-12-01)

The third round changes how the atlas is reached and read, not what it measures.

- **Landing and navigation.** The atlas opens on a Home page (what the atlas is, two starting points, the pillars by layer, how to read points, intensity and size-adjusted values) instead of the Corporate Power map. The bar has eight entries: Home, Metro Viewer, a Pillars menu, a Context menu, Outcomes, Regions, Composite and About; a menu shows the pillar in use (for example "Pillars: Finance"). About is written for readers (how a pillar is built, the rules, sources by pillar); the method log, the Corporate Power rollup check and the file list are folded below.
- **Corporate Power in the standard view.** It has counties, OMB areas and the atlas geography like every other pillar, with command points, intensity, the size-adjusted measure, directed points, net control, headquarters points, companies and secondary sites. The company ledger map (companies, sectors, control flows, sites) opens from it at `#cpi-ledger`; old `#cpi-metro-` and `#cpi-company-` links still open the ledger.
- **Loading.** The Home page loads only the registry. A pillar view waits for the shared files and its own pillar; the other pillars' county files, used by the profile strip, follow in the background, and atlas-level unit files load only for pillars in use. The Composite and Outcomes wait for the pillars they combine. The ledger's 2.3 MB of company sites load only when the ledger is opened. The Metro Viewer loads pillar unit files in parallel.
- **Measure lists** are grouped: Headline, Components, Structure and reliability, Context (not scored), Types and regions; Outcomes by theme (income and poverty, work and skills, health, housing cost, mobility and migration, indices).
- **Scales.** A change measure that is nearly all one sign (95% of areas above or below 0: home prices, income growth, warming) uses a sequential scale over its spread instead of one centred on 0, which coloured every area the same. Log legends say "or less" when the low end is clipped. Ranked lists can run lowest first. Categorical colours follow Paul Tol's colour-blind-safe schemes (leading pillar, pillar types); profiles and growth patterns no longer pair red with green; settlement types use an ordered urban-to-rural ramp.
- **Defaults.** Totals are drawn as bubbles and rates as areas until the reader picks a display, so large rural counties no longer dominate maps of totals. The Composite opens on the metro profiles and Economic Base on income per resident. GDP per job and income per resident use matching years (2024 jobs and population).
- **Names and links.** Pillar names come from the registry (a short name per pillar), so the profile strip, correlation tables and Composite use the same names as the bar. Links keep the view options after `!`: `m=` measure, `d=a|b` display, `w=` Composite weights (for example `#composite-cbsa!w=4,1,1,1,1,1,1,1,1,1`). A Metro Viewer link to an area scrolls its profile into view.

## Pillar review: new data (2026-12-01)

The fourth round adds sources the review asked for, where they could be reached. The environment's network allowlist gained data.bts.gov, ers.usda.gov, www.fema.gov, ffiec.cfpb.gov (and its file host), api.openalex.org, www.sec.gov, the Census geocoder and www.dmdc.osd.mil.

- **Land ports of entry (Infrastructure 3.2).** The 101 land ports with truck traffic join the ports component: inbound trucks over the latest 12 months (BTS Border Crossing Entry Data, November 2025 to October 2026) count as 2 TEU each in the container half; no tonnage. Rail crossings are left out, since BTS reports trains, not containers. El Paso and Ysleta form one complex. Land ports take about 27% of the component, close to surface trade's share of combined sea and land trade by value. Laredo (Webb County) 3.80 port points, Wayne County (Detroit) 3.01, San Diego (Otay Mesa) 2.95, St. Clair (Port Huron) 2.36, El Paso 2.41; the seaports' container half is shared more widely (Los Angeles County's ports 13.65 to 7.19). `regions/pillars/build_regroup.py`.
- **USDA ERS county types (Outcomes).** Residents of counties of each ERS type: economic dependence (farming, mining, manufacturing, government, recreation, nonspecialized; County Typology Codes 2025 edition), the policy types (low employment, low education, population loss, persistent poverty, housing stress, retirement destination) and the Rural-Urban Continuum Codes 2023. Any area shows the type holding most of its residents (a dependence type needs more than half, else nonspecialized) and the share of residents in, for example, persistent-poverty counties. Pieces and subareas take their county's types. `regions/pillars/build_outcomes.py`.
- **Modelled PM2.5 and flood claims (Climate).** Mean daily PM2.5 2021–2022 from the CDC/EPA downscaler by tract, weighted by residents, covers every area of the contiguous states (EPA's AQI covers only monitored counties). NFIP claims with a loss in 2000–2025 and the amounts paid come from OpenFEMA v3 by block group: 1.67M claims, $79.8B; claims on 2010 tracts move to atlas units by housing units, and claims without a tract are shared within their county. Orleans Parish has 444 claims per 1,000 homes (housing units, as corrected in step 5), Harris County 66.
- **HMDA mortgage lending (Housing).** Home-purchase applications decided in 2024, originations, denials and amounts by tract (3.5M originations, $1.36T), as purchase loans per 1,000 households, the denial rate and the average loan. Race and ethnicity fields are not read.
- **Research collaboration (Universities & Research).** Co-authorship links 2021–2025 between US research institutions from OpenAlex, placed in counties by the institutions' coordinates and summed to counties, CBSAs, divisions and CSAs as an undirected flow layer (`regions/pillars/build_research_flows.py`). Only articles and reviews count: OpenAlex also lists datasets, and with them one Richland lab pair showed 1.1M shared works. A pair's links are the smaller of the two institutions' counts, capped at half the smaller one's output (3,815 pairs capped, mostly affiliation errors). 4,737 institutions, 436,180 pairs; the largest CBSA pairs are Boston–New York (126,897 links), Boston–Washington, Boston–Los Angeles, New York–Washington and Baltimore–Washington.
- PM2.5, flood claims and HMDA are tract sums appended to the context layers' county and unit files by `regions/pillars/add_tract_fields.py`, so atlas units are the sums of their tracts and counties the sums of their units.

**Not added, and why.**
- FFIEC CRA small-business lending: the FFIEC site refuses automated requests (403 for every page and file).
- SEC EDGAR headquarters addresses: the SEC requires a user agent with a contact email for automated access. Step 5 adds the script, which reads the contact from the environment; see below.
- DoD duty stations: DMDC publishes them only through an interactive site.
- MIGPUMA migration flows: 5-year PUMS mixes 2010 and 2020 PUMAs, and the 1-year file needs a flow layer at atlas levels in the viewer. Both are left for a later round.
- National Structure Inventory: not reachable, and superseded here by the NFIP claims.

## Pillar review: data fixes (2026-12-01)

A second review of the whole atlas (four reviewers: point pillars in two groups, context and outcomes, app shell) found the arithmetic sound everywhere (every pillar totals 1,000 points; pieces and subareas add to their counties) but several placements and methods wrong. Step 5 fixes the data; the app and the text follow in steps 6 and 7.

- **Finance: bank headquarters (county file v1.0.1).** The v1 county file put Wells Fargo & Company ($1.92T) and SoFi in Marin County, with no holding company assets in San Francisco: the same Marin/San Francisco slip as the Tourism file's ballparks. `regions/pillars/fix_finance_counties.py` re-places the headquarters component for every county from FDIC active institutions: assets summed by top holding company, placed in the county with most of its headquarters city's jobs (2020 Gazetteer place, LODES 2024 all jobs; 147 cities that are not Census places fall back to the bank's county). Foreign parents go to their US headquarters (TD Bank US in Camden NJ, Santander Holdings USA in Boston, HSBC USA, UBS Americas and Barclays US in New York), others to their largest US bank as before; Popular (San Juan) counts only its New York bank. p_hq keeps v1's method (200 points × √ assets per holding company). San Francisco p_hq 0 → 2.75, Marin 2.96 → 0.23, New Castle DE −1.70, Camden NJ +0.90.
- **Health Care: benchmark and catchment.** The regional-jobs benchmark curve is held flat above 500,000 residents (48.2 per 1,000): extrapolated, it asked more of the largest counties than any had, so Harris, Dallas, Cook, Los Angeles and Maricopa got no regional jobs. Harris now 2.12 regional points, Dallas 5.10, Cook 2.14. A Medicare stay counts as regional from 50 km and, beyond 500 km, only at a hospital with a major medical school affiliation (CMS POS): far stays elsewhere were mostly seasonal residents (out-of-state homes made 57–84% of the 50 km+ stays in Maricopa, Clark, Lee, Sarasota and Collier). 613k far stays are left out; Collier's regional stays fall from 11,023 to 1,922, Mayo's (Olmsted) are unchanged at 20,794. Below the county, all stays are placed at the hospital's ZIP like the regional ones (496 pieces had shown more regional than total stays).
- **Industrial & Energy: refining.** Refining comes out of manufacturing GDP as its state's petroleum and coal products value added (BEA SAGDP2 line 31, 2024) spread over the state's refinery counties by capacity, and the county's other manufacturing keeps at least its jobs × the state's value added per job outside refining (QCEW 2025 NAICS 324 jobs; the state's undisclosed remainder shared by capacity). $107.0B of the refinery states' $167.4B comes out (the national-share method took $145B, 90% of manufacturing GDP in 30 of 82 refinery counties; now 7). Jefferson TX keeps $3.06B of $10.55B (was $0.95B), Calcasieu $3.13B of $7.03B.
- **Government & Defense.** State-run schools (QCEW 6111: Hawaii's statewide district held 32,674 of the nation's 64,918 jobs) leave state government like colleges, placed by population where suppressed. Where QCEW withholds a state's whole 6113 total (Hawaii, Delaware, DC, Illinois, Wyoming), its public four-year institutions' employees on IPEDS stand in (not for 6112: two-year colleges are local government in many states). Federal hospitals (VA and military, QCEW 622, own code 1, 367,596 jobs, every county cell disclosed) come out of federal civilian jobs, since Health Care counts them (new field fed_hosp; below the county placed by hospital jobs). The Johns Hopkins Applied Physics Laboratory joins the lab operators: its $2.4B of FY2025 contracts (Howard County) come out of contracts, since its costs are in Johns Hopkins's HERD R&D. Honolulu state points 3.25 → 1.49; Howard County contracts points 1.64 → 0.86.
- **Tourism: outdoor key.** Nature parks (712190) and historical sites (712120) replace all of 712, so museums and zoos, scored in Culture, no longer key outdoor value added. Manhattan 1.18 → 0.39 outdoor points, Cook 1.70 → 1.18, San Francisco 0.65 → 0.30.
- **Climate: flood measures.** Flood claims and payments per home divide by housing units (ACS; the Housing layer's hu, now appended to the climate files by `add_tract_fields.py`), not the NFIP file's residential structures, which ran from 0.14 to 2.95 per housing unit (Orleans 444 claims per 1,000 homes, not 800). The floodplain share and take-up are not shown where FEMA's penetration file records no floodplain structures or fewer than its own floodplain policies: 593 counties (35.6M residents), all of New York City among them, and Collier FL's 25,368% take-up.
- **Outcomes: ERS types.** ERS's 99 (not coded) and −1 are read as missing, not 0. Connecticut's nine planning regions, which ERS leaves uncoded, take their eight old counties' types weighted by census tracts (they had all shown as nonspecialized). The map's economic type shows "Two or more types" where more than one dependence type covers over half the residents (219 counties carry two or more; the old map picked by list order). ERS's Industry_Dependence_2025 code was considered and not used: it disagrees with the type flags in 600+ counties.
- **Corporate Power: companies present.** "Companies present" is not additive; CBSAs, divisions and CSAs now read a count of companies present once per area (co_levels in the county file, built by `build_cpi_units.py`) instead of the sum of their counties (New York CBSA 653 → 543). Secondary sites remain divisional headquarters and regional offices and major sites; foreign companies' US headquarters count in directed points.
- **Corporate Power: headquarters addresses (run in step 8).** `regions/pillars/build_cpi_hq_addresses.py` matches ledger companies to SEC filers (1,964 of 2,692 with a US headquarters: 1,909 on the normalized name, 55 on a name that extends it), reads their EDGAR business addresses and geocodes them (Census batch geocoder: 1,605 matched); `build_cpi_units.py` then moves a company's headquarters sites to the address when it lies within 60 km of the ledger point (1,598 sites), and they become located sites instead of city points (city-level sites 9,154 → 7,637). SEC asks automated clients for a contact in the user agent; the script reads it from SEC_CONTACT (or ~/.sec_contact) and never stores it. CBSA, division and CSA totals are unchanged; counties move where headquarters sit in suburbs (St. Louis city −3.34 points to St. Louis County, Franklin OH −1.07 to Delaware OH, Williamson TN −0.87 to Davidson). The ledger map (data/pillars/cpi/core.json) carries the new coordinates.

## Pillar review: app fixes (2026-12-01)

Step 6 fixes what the review found in the app itself.

- **History.** Every view writes its state to the address through one helper (`Atlas.setHash`): a new view, level or area adds a browser history entry, so Back returns to it (Finance → Composite → Home); a change of options only (measure, display, weights, after `!`) or the expansion of a short link (`#labor` → `#labor-cbsa`) replaces the entry. Back within a pillar returns to the previous area.
- **Composite weights.** The panel keeps the focus and scroll position on the slider or share box being changed, so the arrow keys keep moving a slider; a typed share is kept in the link like a dragged weight.
- **Loading.** Outcomes no longer waits for the 2.3 MB Corporate Power ledger and the 2.3 MB migration flows before drawing: the indices' inputs (the ledger's concentration figures for CBSAs, divisions and CSAs, and the IRS migration totals per area) come from one 270 KB file, `data/pillars/indices/inputs.json` (`regions/pillars/build_index_inputs.py`). Flow sections at the atlas levels say the flows are built for counties, CBSAs, divisions and CSAs instead of offering a Load button that found nothing.
- **Accessibility.** The shown view is the page's main landmark, with a skip link; the page title names the view; a view opened from the bar or a Home card takes the focus; the large containers are no longer live regions (a one-line status announces the view). Muted text is #6b6963 on the light theme (4.9:1 on the page, was 3.9:1). The Composite profile "Balanced" is darker, so it no longer matches the land colour.
- **Phones.** The ledger's level buttons wrap (no sideways scroll at 390 px), legends stay under 92 px and scroll, and the bar scrolls its current entry into view, with a fade at its right edge.
- **Metro Viewer.** Indicators use QCEW 2025, as the pillar views do (they had used 2024). The US figure is the 50 states and DC (Puerto Rico had been counted outside BEA: poverty 12.45%, was 12.73%). Life expectancy and upward mobility show one decimal, the Gini three. A value most areas share (small-town share: 0% in 112 of 113 metros) is not ranked. The peer finder takes income per resident on a log scale too, and its note names the logged indicators. A link to a CBSA the viewer does not cover (#metro-10180) says so instead of silently opening New York.
- **Panels.** The new data appear in the area panels, not only on the maps: Climate shows PM2.5 and flood claims (with the US rate), Housing shows HMDA purchase lending (loans per 1,000 households, denial rate, average loan, each against the US), Outcomes shows the USDA economic type, rural-urban code and policy-type shares. The registry lists the four new sources as components, so About's sources and the panels' source notes include them. The university R&D table left the Innovation panel; Climate's type sentence says "per resident" and "all hazards"; the persistent-poverty description includes ERS's 2007–11 test; ranked lists of a USDA policy type are not offered for counties and atlas units, where each is 0% or 100%.
- Not changed: the Metro Viewer's pillar intensity is per resident for every pillar, while the pillar views use per job or per working-age resident for some; its label says so.

## Pillar review: text and checks (2026-12-01)

Step 7 brings the words in line with the numbers.

- **Checks.** Every point pillar's Checks (the national panel's validation paragraph) are recomputed from its current county file by `regions/pillars/refresh_checks.py`: CBSA rank correlations with population and Corporate Power, log R² and elasticity, the top 25, and the sensitivity of the top 25 to ±50% on each weight, with the changes to the top 10 in words. The summary and totals sentences are rewritten by hand (`regions/pillars/checks_prose.json`). Research: New York 66.3 leads Boston 44.5 (the old text still had Boston at 67.5); Infrastructure: New York 44.9, Los Angeles 31.9 (was 90.0 and 45.1); Tourism: Los Angeles 56.6 ahead of New York 54.7; Health: New York 75.0.
- **Method text.** Corrected in the measure descriptions, panels and registry: Health's benchmark (a curve through the median county, flat above 500,000; was "size-class median") and catchment (50 km, beyond 500 km only at major teaching hospitals; was "neighbouring counties of the same metro"); generation in proportion to MWh (was "√ per plant"); refining out of manufacturing GDP; the outdoor key without museums and zoos; ports per complex and transit per metro system; Talent's notes (333 of 1,000 points allocated from OEWS areas; the v1 higher-education text marked as such); Innovation's Form D and NSF caveats; the Composite's links (weights are kept) and its leading pillar (standardized, not shrunk intensity). The build_regroup docstring follows.
- **Atlas-level notes.** A county piece's note says it takes its own values from the pillar's sources (keyed where a source is countywide), instead of both "allocated field by field" and "built on atlas units"; the Composite's says the same; an area's chip counts atlas units, not counties, at the atlas levels; Corporate Power's version reads v19.2 (it showed "vv19.2", and the ledger v19.1 and v19).
- **Names and wording.** The bar's current entry uses the short pillar name, as the profile strip and the Composite do; "across 2023 counties" reads "across the 3,144 counties (2023 boundaries)"; the Outcomes sheet link and "ten point pillars" are named correctly; the Metro Viewer's and Outcomes' source rows no longer show file paths or "Labor".
- **Composite profiles and contrasts.** Re-clustered on the step-5 data (silhouette 0.307; 9 CBSAs change profile). The four contrast tables are recomputed from the current pillars (`build_profiles.py`); the R&D branch shares still come from the 2026-11-18 patent flows.
- **About.** The method log gains review steps 1 and 2, and the regroup entry says the size-adjusted fit is on CBSAs of 100k+ since step 2.
- **Input provenance.** `regions/pillars/fetch_hmda_tracts.py` and `fetch_nfip_claims.py` (the scripts that made the HMDA and NFIP inputs) are committed with their filters: HMDA counts home-purchase applications with a decision, all liens, occupancies and property types (manufactured homes and their chattel loans included, which raises denial rates in parts of Texas, Louisiana and the Carolinas: now said in the measure text).
- **Size-adjusted measure.** The step 2 note claimed its rank correlation with population was about 0 in every pillar; it runs from −0.20 to +0.16 across all CBSAs and +0.10 to +0.40 among CBSAs of 100k+ (corrected above).

## Pillar review: method choices (2026-12-01)

Step 8 settles the four method questions the second review left open, after each option was run against the data.

- **Universities & Research: dollars^0.75.** Each institution's university R&D and each recipient's nonprofit research count as dollars^0.75 instead of their square root (`build_research.py`, EXP). Under the square root the 446 institutions under $5M held 8.6% of university R&D points for 0.58% of the dollars, so a metro with many small campuses (Dallas, $1.55B) scored level with one with a few large ones (Baltimore, $4.37B). Now they hold 2.4%. Linear (1.0) was considered and not taken: it lets Johns Hopkins alone count as $4.1B. The university/nonprofit split follows the same compressed national dollars, so nonprofit research falls from 11.4% to 6.2% of the pillar. New York 63.9 and Boston 44.3 still lead; Baltimore rises to 9th (from 12th), Atlanta to 10th, Dallas falls to 12th, Ann Arbor rises to 19th (from 27th).
- **Size-adjusted measure: two size classes.** Expected points come from a fit within the area's size class: CBSAs of 100k–1M, or the 56 of 1M+ (`saFit` in the viewer). One fit across both left the largest metros below expected wherever a pillar's slope is above 1 (Corporate Power 1.73: New York 0.46×, Los Angeles 0.32×). Capping the slope at 1 was tried and rejected: it turns the measure back into intensity (New York 8.72×; rank correlation with population among 1M+ metros +0.36). A curve or a bend at 1M barely helped (New York 0.61×). By class, the rank correlation with population is near zero within each class in every pillar (−0.10 to +0.06 among 1M+ metros); Corporate Power's New York is 1.00×, Research's 1.25×, Health's 1.58×. The cost is a step at 1M residents: an area is compared with metros of its own class.
- **Innovation: high-propensity formation.** Formation counts high-propensity business applications (those likely to become employers: Census Business Formation Statistics BA_HBA), estimated per county as its applications × its state's 2025 high-propensity share (BFS publishes only all applications by county). Shares run from 22% (Washington) to 39% (New York), US 29.7%; 1.66M of the 5.59M applications. This was chosen to discount filings without employer intent, which were thought to lift Miami; Florida's share is in fact 31%, above the US, so Miami stays (10th, from 11th). New York and California gain; Texas, Georgia and Washington lose. The environment's network allowlist gained www.census.gov for the BFS file.
- **Types.** The sector-mix typology (manufacturing, government, health and education, professional and corporate…, from covered jobs by sector) is Economic Base's type; it had been shown as Talent's, where it said nothing about degrees, skilled jobs or dynamism. Talent has no type: a type built on its three components labelled 883 of 925 CBSAs balanced, since the components move together.
- The Composite profiles are re-clustered on the new Research and Innovation points (silhouette 0.33; 53 CBSAs change profile from the published step-2 clustering), and the Checks are refreshed.

## Pillar expansion, stage 1: Manufacturing and Energy & Resources (2026-12-05, atlas v239)

Plan: `docs/specs/pillar-expansion.md`. Industrial & Energy (v3.1) splits in two; nothing new is fetched.

- **Data.** `regions/pillars/split_industrial.py` splits the combined files. `build_regroup.py` calls it before writing, so `make regroup` writes both pillars; run alone, it converts the regroup files in place and writes the published detail and flows files (`--detail`, `--flows`, `--out-pub`). Each component's points are its old points × new weight ÷ old weight, so every area keeps its shares of the national totals.
  - **Manufacturing** (keeps the ID `industrial`, v4.0): manufacturing jobs 50, manufacturing output 50 (pharmaceuticals and medical devices stay Health Care's; refining stays out of output). Points from cells filled for suppression go with it. Detail: the 21 manufacturing industries.
  - **Energy & Resources** (new ID `energy`, v4.0): agriculture 22.7, extraction 22.7, net generation 22.7, refining 13.6, clean-energy build-out 18.2 (the old 12.5 : 12.5 : 12.5 : 7.5 : 10). Its filled points were not recorded in the combined file, so its fill field is 0 and says so. Detail: power plants, clean-energy plants and refineries. The power plant control flows (EIA-860 operators) and the power control regions move here.
  - **Checks.** Both files total 1,000 at county and unit level; pieces add to their counties (5e-7) and the 1,621 subareas to their units (2e-6); in every county 0.45 × Manufacturing + 0.55 × Energy & Resources gives the old points.
  - **Checks (925 CBSAs):** Manufacturing ρ population 0.75, log R² 0.72, elasticity 0.93, largest top-25 shift 3 (Los Angeles, Chicago, Houston, Dallas, New York). Energy & Resources ρ 0.48, R² 0.37, elasticity 0.63, shift 15 (Houston, Midland, Bakersfield, Chicago, Phoenix): it follows population least of all pillars.
- **Typologies.** Energy & Resources keeps the component groups (farm economy, oil, gas and mining, power generation, refining, clean-energy build-out). Manufacturing is typed by its industry mix: the share of manufacturing jobs in eight groups of 3-digit industries against the US share (food and beverage; wood, paper and printing; chemicals and plastics, with petroleum and coal products; metals and materials; machinery and electrical; electronics; transportation equipment; textiles, furniture and other goods), pulled toward the US mix as if each area had 500 more manufacturing jobs, threshold 1.5×; "Light manufacturing" when the pillar is under half the US rate for the area's size, "Diversified manufacturing" when no group passes.
- **Measures.** Manufacturing: points, intensity per job, size-adjusted, effective industries, reliability, its two components, manufacturing share of jobs, GDP per manufacturing job, type. Energy & Resources: points, intensity per job, size-adjusted, its five components, mining, oil and gas share of jobs (new), clean-energy build-out per 1,000 jobs, share under construction, power control regions, type.
- **Composite.** Eleven pillars with **equal default weights** (every pillar 1), replacing the tiered defaults. Links with ten weights are read in the old order and Energy & Resources takes 1 (`CW_ORDERS` in `pillar-view.js`). Leading-pillar colours are keyed by pillar, so adding one keeps the others' colours (Energy & Resources: Tol's vibrant orange). With equal weights the top ten keep their members (Washington moves above Chicago); energy metros gain (Midland 80th → 64th, Bakersfield 79th → 67th, Corpus Christi, Beaumont) and Fayetteville AR, Reno, Bridgeport and Des Moines lose about ten places.
- **Metro profiles (v2.1).** Re-clustered on the eleven pillars (`build_profiles.py`): silhouette 0.28, R² 0.46 (0.13 for six population-size groups); 89 of 925 CBSAs change type, 32 of them from Balanced to the energy-led profile. That profile's centre has Energy & Resources at 2.2× and Manufacturing at 1.0×, so it is renamed **Energy, resource and port centers** (was Industrial, energy and port centers) and found by the higher mean of the two pillars' centres. Metros led by manufacturing alone mostly sit in Balanced (Manufacturing-leaning, 99 CBSAs) and Branch-plant metros (80). Two naming rules changed: a subtype is named only for a pillar in which it is at or above the national rate, and the largest subtype stays the profile's core unless it stands apart in such a pillar (before, "Research and resource towns" named the 54 ordinary Research hubs only because their six venture siblings had little energy).
- **Links.** `#industrial…` opens Manufacturing; one that shows an energy measure (`!m=p_gen`, `p_ag`, `p_ext`, `p_ref`, `p_clean`, `cmw`, `cbs`, `creg`) opens Energy & Resources instead (`atlas.js` route).
- **Metro Viewer.** The profile lists both pillars' points and intensities (the registry's unit files).

## Pillar expansion, stage 2: Professional Services (2026-12-05, atlas v240)

A new Function pillar, ID `professional` (v1.0): services sold to firms elsewhere. `regions/pillars/build_professional.py` (`make professional`) writes `professional_counties.json`, `professional_units.json` and `professional_detail.json` (published as `data/pillars/professional/`).

- **Jobs.** QCEW 2025 private NAICS 54 (9.64M in counties, Economic Base's figures with suppressed cells filled) less computer systems design (5415, 1.98M: Technology & Information's from stage 3) and biotechnology R&D (541714, 263k: Health Care's): **7.39M professional jobs**, pay $892B. Management of companies (55) stays out (Corporate Power's headquarters).
- **Components (decided at the start of the stage).**
  - Regional professional jobs, 50: jobs above the rate per resident expected for the county's population (log rate on log population across counties of 5,000+, shifted through the median county, flat above 500,000 residents, as Health Care's regional jobs). Benchmark per 1,000 residents: 5.68 at 25,000, 10.89 at 150,000, 16.87 from 500,000. 3.18M jobs are above it.
  - Regional professional pay, 50: those jobs × the area's average professional pay ($431B), which favours high-wage centres (San Jose $236k per job, San Francisco $185k, Boston $173k, against $120k nationally).
  - Dropped: a measure of large firms' offices (no usable public source).
- **Industries.** The eight 4-digit industries (legal; accounting; architecture and engineering; specialized design; consulting; scientific R&D less biotech; advertising; other) come from QCEW's county cells; a suppressed cell takes its state's undisclosed remainder by NAICS 54 jobs, and each county's industries are scaled to its NAICS 54 total. They give the structure measure (effective industries), the panel's list and the type: legal, accounting and tax, architecture and engineering, consulting, research and development, advertising and design, other, by share of professional jobs against the US share (pulled toward the US mix as if each area had 300 more jobs; threshold 1.3×).
- **Atlas units.** Pieces take jobs, pay and industries by their share of the county's NAICS 54 jobs (QCEW piece file), and regional jobs and pay by their own professional jobs and residents against the rate for their county's population; subareas the same within their piece by the subarea NAICS 54 key. Pieces add to counties within 4e-7 and subareas to pieces within 6e-7. In the viewer, the industries of pieces use the private NAICS 54 key (`CLASSK`).
- **Checks (925 CBSAs).** Leaders New York (132), Washington (71), Los Angeles (55), Chicago (45), Boston (39); by intensity among 250k+, Boulder, Huntsville, Washington, Trenton, Durham. About 350 small CBSAs have no jobs above the benchmark and no points, so ρ with population is only 0.40 (ties at zero); elasticity 1.28; no ±50% weight change alters the top 10.
- **Overlaps.** Federal contractors in engineering and consulting count here by jobs and in Government & Defense by contract dollars. Talent counts residents' degrees and occupations, not jobs by industry.
- **Composite and profiles.** Twelve pillars at equal weights; eleven-weight links (made between the stages) are read in that order. Profiles v2.2: silhouette 0.28, R² 0.45 (0.13 for population groups); 77 CBSAs change type, 38 of them from Branch and residential metros to Balanced (Branch metros now stand out mainly by having few professional jobs). Command centers lead in Professional Services as well (1.47×). Innovation & Venture and Professional Services are the closest pair of intensities (0.65); the viewer's correlation note now names the closest pair rather than claiming none exceeds 0.6.
- **Viewer.** Measures: points, intensity per job, size-adjusted, effective industries, reliability, the two components, professional share of jobs, pay per professional job, regional jobs per 1,000 residents, type. Colour: Tol's vibrant blue.

## Pillar expansion, stage 3: Technology & Information; Innovation & Venture dissolved (2026-12-05, atlas v241)

**Patent map.** `regions/pillars/cpc_pillars.py` lists, class by class, which pillar each primary CPC class (3 characters) belongs to. Innovation & Venture's fractional patents (708k granted 2021–2025, by inventor county; the detail file's classes add up to each county's patents) split as: Technology & Information 329k (46.5%: computing, communication, electric elements, semiconductors, storage, circuitry, health ICT, checking and signalling, displays, acoustics, circuit boards, optics, photolithography, MEMS); Health Care 115k (16.2%: medical science, organic chemistry, biochemistry, combinatorial chemistry); Manufacturing 227k (32.0%: every other class, measuring instruments and vehicles included); Energy & Resources 37k (5.2%: agriculture, electric power, drilling and mining, petroleum, wind and water motors, nuclear, steam, fertilisers, gas storage). Atlas units take Innovation & Venture's placed patents (inventors by city, shared by degree-holding residents) times their county's class shares.

**Technology & Information** (new ID `tech`, v1.0; `build_tech.py`, `make tech`): tech jobs, tech pay and technology invention, a third each.
- Jobs: QCEW 2025 private software publishing (5132, 571k), telecommunications (517, 537k), data processing and hosting (518, 432k), web search and other information (519, 161k) and computer systems design (5415, 1.98M, Professional Services' fill): **3.68M jobs, $704B pay**. Suppressed cells of the four information industries take the state's undisclosed remainder by NAICS 51 jobs and never exceed the county's NAICS 51 jobs. Film, broadcasting and print publishing stay Tourism's; broadband stays Infrastructure's.
- Units: the information industries by NAICS 51 jobs and computer systems design by NAICS 54 jobs (QCEW piece file; subarea keys), patents as placed. Pieces add to counties within 5e-7.
- Types by industry mix (five industries; threshold 1.3×, 300 jobs of shrinkage). The patent flows (assignee headquarters to inventors; co-invention) move here unchanged, for all technologies.
- Checks: leaders San Jose (101), San Francisco (91), New York (72), Seattle (58), Washington (44); by intensity among 250k+, San Jose (12.9×), San Francisco, Boulder, Seattle, Austin. ρ population 0.88, elasticity 1.31; ±50% weight changes move at most San Diego into the top 10.

**The other parts of Innovation & Venture** (`dissolve_innovation.py`, which converts the regroup and Finance files in place and leaves converted files alone):

| Pillar | New component | Weights now |
|---|---|---|
| Health Care (v3.2) | invention in drugs, biotech and devices, 10% | regional jobs 27, stays 27, physicians 13.5, life sciences 22.5, invention 10 |
| Manufacturing (v4.1) | invention in machinery, materials and other goods, 15% | jobs 42.5, output 42.5, invention 15 |
| Energy & Resources (v4.1) | invention in energy technologies and agriculture, 10% | agriculture, extraction, generation 20.45 each, refining 12.27, build-out 16.36, invention 10 |
| Talent (v3.1) | business formation (high-propensity applications), 20% | degree holders 30, skilled occupations 30, dynamism 20, formation 20 |
| Finance & Capital (v1.1) | risk capital (Form D and SBIR/STTR, half each), 15% | jobs 25.5, deposits 21.25, advisers 21.25, bank headquarters 17, risk capital 15 |

Other components keep their points × new weight ÷ old weight. Every file still totals 1,000 and adds up through pieces and subareas. Leaders barely move: Manufacturing Los Angeles, Chicago, Houston; Energy & Resources Houston, Midland, Chicago; Health Care New York, Boston, Los Angeles; Finance New York, Boston, Los Angeles; Talent New York, Los Angeles, Chicago. New typology groups: Medical invention (Health Care), Energy and farm invention (Energy & Resources), Venture and SBIR capital (Finance).

**Links.** The registry keeps Innovation & Venture with `status: retired` and `successor: tech`; `atlas.js` sends any `#innovation…` link to `#tech…` (a measure Technology & Information lacks falls back to its default) and leaves retired pillars out of the bar. In Composite links, an Innovation & Venture weight goes to Technology & Information.

**Composite and profiles (v2.3).** Still twelve pillars at equal weights. With Technology & Information, k = 7 no longer found a resort profile (the resort metros merged into the national mix), so the profiles use **k = 8**: the seven familiar types return and the capitals split by rule into **Tech and knowledge hubs** (the highest Technology & Information centre: 13 CBSAs, Washington, Boston, San Francisco, Seattle, San Diego, Denver, Austin, San Jose; technology 2.9×, professional services 2.3×) and **Command centers** (the highest Corporate Power among the rest: 30, New York, Los Angeles, Chicago, Dallas, Atlanta, Miami, Philadelphia, Detroit), whose subtypes are Corporate and professional capitals and Industrial and medical headquarters. Silhouette 0.29, R² 0.48 (0.13 for population groups); 61 CBSAs change profile. Talent and Technology & Information points rank-correlate at 0.91; Technology & Information and Professional Services are the closest intensities (0.71). The viewer's correlation notes now list the pairs from the data.

## Pillar expansion, stage 4: Housing and People & Migration (2026-12-05, atlas v243)

Housing & Demographics is split into two context views over the **same data files** (`data/pillars/housing/counties.json`, `units.json`, `levels.json`; the IRS migration flows file): nothing is rebuilt.

- **Housing** (keeps the ID `housing`): median home value and rent, value ÷ income, rent burden, homeownership, vacancy, permits and the apartment share of permits, FHFA price changes, HMDA home-purchase lending, and median household income (for affordability). Poverty is no longer shown here (it is in Outcomes & Opportunity). No typology.
- **People & Migration** (new ID `people`, registry `kind: context`): population and its change, net domestic and international migration, natural change, median age, the age shares, foreign-born share, the IRS migration flows and migration sheds, the population-share types (immigrant gateway, retirement, young adult, family; moved from Housing & Demographics), and, from Outcomes & Opportunity, the settlement type, USDA economic type, rural-urban continuum and the four USDA policy-type shares. The view loads Outcomes' county file for those types; the diversity index stays in the panel only, not mapped or ranked, as before.
- **Outcomes & Opportunity** no longer lists the settlement and USDA types; its panel points to People & Migration.
- **Links.** `#housing…` opens Housing; one showing a People & Migration measure (`pch`, `dmig`, `medage`, `fbs`, `creg`, `typ` …) opens People & Migration; `#indices…!m=settle` (or `ers`, `rucc`, `e_*`) opens People & Migration. Each panel links to the same area in the other view.

## Politics and Religion split (2026-12-12)

The Politics & Religion context view is split into **Politics** (ID `politics`: margins, swings, third-party share,
turnout) and **Religion** (ID `religion`: adherents, traditions and congregations), over the **same data files**
(`data/pillars/politics/counties.json`, `units.json`): nothing is rebuilt. The registry has one entry for each; Religion's
lists `data/pillars/politics/` as its files, and the viewer loads them once (`loadP` reads Religion under the Politics
ID). Links showing a religion measure (`#politics…!m=adh|evan|cath|mprt|bprt|lds|jew|mus|cngpc`) open Religion. Each
area panel links to the same area in the other view. The Metro Viewer is unchanged (one group, one similarity set).
Fixed in passing: the panels' county lists for Environment & Nature and Politics showed residents as points.

## Votes and religion in the Metro Viewer (2026-12-07, atlas v254)

The Metro Viewer's indicator tables gain 12 indicators (82 in all; `regions/atlas/measures.yaml`, group Politics &
Religion): presidential margin 2024 and 2020 (Democratic minus Republican, points of all presidential votes), turnout 2024
(votes per citizen 18+), religious adherents, Evangelical, Catholic, Mainline, Black Protestant, Latter-day Saints, Jewish
and Muslim adherents (shares of residents) and congregations per 10,000 residents. `build_politics.py` writes its tract
values (`regions/pillars/politics_tracts.csv.gz`), and `build_indicators.py` sums them like every other tract component, so
atlas units, subareas, community areas, districts, sub-metros and metros add up from the same tracts (Democratic minus
Republican votes are one signed component, so a margin is a ratio of two sums). Margins are shaded in fixed bands centred
on an even result (R+30 or more, R+15–30, R+5–15, within 5, D+5–15, D+15–30, D+30 or more; red for a Republican lead,
blue for a Democratic one), the same in every metro; the other indicators use the viewer's usual classes. A fifth
similarity set, Politics and religion, compares areas on the two margins, turnout, adherents, the Evangelical, Catholic,
Mainline, Latter-day Saints, Jewish and Muslim shares and congregations (community areas: precomputed in their peers files
by `build_community_files.py`). The Black Protestant share is shown but left out of the comparison, as the race and
ethnicity shares are unless the viewer's switch adds them. The other four sets are unchanged. Religion figures are county
rates, so areas within one county share them.

## Politics & Religion (2026-12-07, atlas v252; religion v253)

Stage 3 of the context expansion (docs/specs/context-expansion.md): a new context view, `politics`, built by
`regions/pillars/build_politics.py` (`make politics PILLARS=... RAW=...`). Every field is a sum over 2020 census tracts,
so whole-county units equal their county and pieces and subareas add up from their tracts. Context only: never in
points, typologies, the Composite or community grouping (decided 2026-12-07: treated like the other context views).

- **Presidential votes 2016 and 2020:** Voting and Election Science Team precinct files (Harvard Dataverse, CC BY 4.0;
  certified results with precinct shapes, one file per state). National totals match the certified results within a
  few thousand votes (2020: Biden 81,288,217 against 81,283,501 certified; 2016: Clinton 65,851,600 against 65,853,514).
  2020 county margins match an independent county file to a median of 0.00 points; the 2016 county file disagrees by
  more than 5 points in 15 counties, where it is the one in error (Poinsett, Arkansas: 5,027 votes there, about 7,700
  certified).
- **Presidential votes 2024:** New York Times precinct map, one GeoJSON per state (int.nyt.com; NYT C-UDA, non-commercial,
  credited in the panel and registry), then scaled within each county to its reported totals (tonmcg county file, MIT):
  Harris and Trump votes each to their county total, third-party votes by the same coverage factor. Counties the NYT
  covers for less than half of their two-party vote take their county totals split by the tracts' 2020 votes (listed in
  the county file's `est24`). Alaska has no usable 2024 precincts (absentee and early votes are reported district-wide):
  its statewide total is spread by the 2020 pattern. Fallbacks in this build: Alaska, Oklahoma and Tulsa counties
  (absentee votes reported countywide), ten South Dakota counties and Issaquena, Mississippi. National result as built:
  Harris 75,006,739, Trump 77,294,799 (certified 75,017,613 and 77,302,580). Puerto Rico has no presidential vote.
- **Religion (v253):** U.S. Religion Census 2020 county file (ASARB; downloaded from the Association of Religion Data
  Archives, which asks that ARDA and the collectors be credited, done in the panel and registry). 3,143 counties,
  161.0 million adherents in 355,998 congregations: Catholic 61.9M, Evangelical Protestant 54.6M, Mainline 17.2M, Black
  Protestant 7.4M, Latter-day Saints 6.5M, Muslim 4.5M, Jewish 1.4M (Conservative, Reform, Orthodox and other Jewish
  groups summed), Orthodox Christian 1.2M, other groups 6.4M (ASARB's Other tradition less those three). The file uses
  2020 counties; each county's figures go to its tracts by population (by the tract's 2020 county, so the old
  Connecticut counties land in the planning regions), so pieces and subareas carry their county's rates.
- **Placement:** each precinct's votes go to the 2020 tracts it overlaps in an equal-area projection (EPSG:5070), in
  proportion to the overlap's share of the tract's area times the tract's citizens of voting age; precincts touching
  no tract go to the nearest. Every vote was placed in 2016 and 2020.
- **Turnout:** all presidential votes ÷ citizens 18 and over (Census CVAP special tabulation, ACS 2020–24, tract totals;
  the file's race and ethnicity lines are not read). Small areas can exceed 100% where precincts and tracts do not line up.
- **Viewer:** margins (Democratic minus Republican, share of all votes) and swings on a blue–red diverging scale
  centred on an even result (blue: Democratic lead or swing; red: Republican), fixed at ±60 points for margins; turnout
  and third-party share on sequential scales. Measures whose data a build lacks are left out of the list.

## Environment & Nature additions (2026-12-07, atlas v251)

Stage 2 of the context expansion (docs/specs/context-expansion.md). Environment & Nature now has its own county and
unit files (`regions/pillars/build_environment.py`, `make environment PILLARS=... RAW=...`), version 3.0. They carry
the air, emissions and generation fields of the Climate files unchanged (the panel and maps read the same values as
before) and add these, summed from 2020 census tracts for counties, atlas units and subareas alike:

- **Toxic releases:** EPA TRI 2024 basic data file, on-site releases to air, water and land in pounds, 21,373
  facilities placed by their coordinates (2.84 billion lb). Map measure: pounds per resident. Reported amounts, not
  exposure; a few metal mines and smelters hold most of the total.
- **Superfund sites:** EPA SEMS through Envirofacts, National Priorities List final and proposed (1,355 sites placed
  in the states and DC). Map measure: sites per 100,000 residents.
- **Drinking water:** EPA SDWIS through Envirofacts: active community water systems and their population served
  (49,342 systems), the counties each serves (`geographic_area`, county names matched to FIPS, a system serving several
  counties split evenly), and health-based violations that began in 2025. 319 million residents served; 14.0 million on
  a system with a violation (4.4%). 1,223 small systems list no matching county and are left out. A county's figures
  are shared to its tracts by population, so pieces and subareas take their county's rate (said in the panel).
- **Protected land:** USGS PAD-US 4.0 GAP status layer (1.47 million polygons): fee and easement land, overlaps
  counted once, Proclamation boundaries and the layer's private filler left out. Lower 48: rasterized at 120 m on the
  NLCD grid, GAP 1–2 drawn last so the higher status wins where areas overlap. Alaska and Hawaii: polygons intersected
  with tracts in equal-area projections (each tract projected on its own; the Aleutians cross the 180th meridian).
  Share of area (land and inland water). GAP 1–2 county totals agree with USGS's own county tabulation (Los Angeles
  1,702 vs 1,703 km², Harris 55 vs 55, Hawaii 2,420 vs 2,422, Larimer 1,693 vs 1,654); USGS's tabulation also counts
  marine and unknown-manager areas, which the atlas leaves out. Leaving those out, the median county ratio of the
  atlas's total to USGS's is 1.000 (2,020 counties with 50+ km²); the atlas does not count American Indian lands as
  public land (USGS tabulates 414,000 km²), and counts somewhat more easement land in a few eastern counties.
  National total 3.50 million km² (37% of area), 1.24 million km² GAP 1–2.
- **Land cover and tree canopy (lower 48 only):** Annual NLCD 2025 land cover and USFS tree canopy cover 2025 (v2025-6),
  read through the files' overviews at 120 m (4×4 cells of 30 m). Shares of land (water left out): forest 41–43,
  wetland 90/95, cropland and pasture 81/82, developed 21–24, shrub/grass/barren 31/52/71. Lower-48 totals: forest 24%,
  cropland and pasture 24%, developed 7%, wetland 6%; tree canopy 22% of area. Satellite canopy reads low in dense
  cities (Manhattan 7%).

Viewer: the view loads its own files (data key `env`), counts monitored counties once when areas are added, and gains
measures for each addition and panel sections Pollution and water and Land and nature. Context only: not ranked, no
points, no typology.

## Typologies release A: business centres, employment districts, payroll addresses (2026-12-18)

Published as atlas v284-v285. Plan and decisions: `docs/specs/typologies-integration.md`; build: `regions/typologies/` (README there), `make typologies`
before `make keys`.
- **Payroll addresses** (`payroll_adjust.py`): 425 addresses where an employer reports staff who work elsewhere, 1.96M
  jobs: 297 school-district or college-system offices (1.48M; 290 go to their own district's schools by teachers, NCES
  Common Core of Data 2023; 6 to a university campus; 1 to the county's public schools), 100 home-care agencies (0.38M, by
  residents) and 28 payroll or staffing firms (0.10M, by jobs). **Everywhere** (owner's decision): the allocation keys
  (`regions/keys/build_keys.py` `lodes_keys`, so county pieces, sub-districts and community areas) take the moved jobs
  and their earnings bands; national and county totals are unchanged (school districts can cross a county line). QCEW
  and BEA by unit, the indicators (checks ok), community files, Economic Base, momentum and the atlas geography
  (`build_atlas_geo.py --geography-only`) were rebuilt. Community-area QCEW jobs moved 5% or more in 2,940 of 13,736
  areas (1% or more in 5,608). The cluster builds take only the removals: moved-in jobs are worked across homes and
  schools, not in a cluster.
- **Dense business centres** (`regions/metros/build_job_centres.py`): now on Census Gazetteer land (rivers and lakes left
  out) and less the payroll removals: 483 centres (was 490) in 110 metros. 25 re-shaped centres kept their curated names
  by job overlap (`carry_centre_names.py`) or were named by hand; with Orange County Public Schools' payroll removed, Walt
  Disney World is Orlando's largest centre and Downtown Orlando stays its CBD (curated kind).
- **Local centres** (466) and **employment districts** (1,511: 126 airport, 18 corporate campus, 196 business park,
  57 medical campus, 28 institutional, 66 retail and services, 206 mixed employment; 21 port, 166 logistics,
  210 manufacturing, 417 mixed industrial), named from the review (`names.csv`, carried by job overlap) and a naming pass
  for 48 new items; `check_typologies.py` ok.
- **Metro Viewer**: map detail, Economy: "Business centres" coloured by function (dense solid, local dashed; size by
  jobs; the card gives kind, function and position, size grade, flag and payroll note) and "Employment districts"
  (outlines and a square per district, coloured by type; the card gives type, family, jobs, size, land and the main
  sectors). Cards open on hover and stay on a click or tap. Map detail layers are kept in links (`!d=`).

## Map detail in the Metro Viewer (2026-12-08, release 2.2; transport and classed institutions 2026-12-11)

A "Map detail" menu (a button listing the layers that are on, opening a grouped multi-select with All, None and Done) adds layers over the shading, under the boundaries; points and their labels sit on top. Water and business centres are on by default; the choice is remembered per browser (an older "Parks & institutions" choice turns on both new layers).
- **Land and water**
  - **Water:** TIGER/Line 2020 inland water (AREAWATER) of the metro's counties, bodies of 25 ha+, merged.
  - **Urban areas:** Census 2020 urban areas (cartographic boundary file), dashed outlines.
  - **Parks:** the park features of 20 ha+ behind the community-area land use (`docs/specs/community-areas.md`, release 2.2): TIGER park landmarks and PAD-US 4.0 government fee and designation land. In bundles, loaded only when the layer is on.
  - **Institutions:** the other land-use features of 20 ha+, coloured by kind: campus, hospital, military (TIGER MIL), airport grounds, prison, civic centre, cemetery. Small (about 2,800 features in all), so kept in each metro's main file.
- **Transport**
  - **Highways:** TIGER/Line 2020 primary roads (MTFCC S1100, limited-access), merged per class: interstates (route type I) and other freeways. Amber with a dark outline, so they read on any shading.
  - **Rail lines:** BTS NTAD North American Rail Network, main lines only (NET = M; yards, sidings, spurs and abandoned track are left out): freight (dashed grey) and lines with intercity or commuter service (PASSNGR set, violet). Rapid transit from the NTAD National Transit Map routes (GTFS route types 1 and 12: subway, metro, monorail, near-black) and light rail and streetcars (types 0 and 5, teal). Each class is merged, clipped and simplified; each line has a halo in the page colour.
  - **Airports:** the airports of the Infrastructure pillar's county file (FAA CY2025 enplanements and all-cargo landed weight) with 10,000+ boardings or 50M+ lb of cargo, at their FAA airport points, inside the metro. A plane in a disc sized by passengers; the code is labelled at 1M+ boardings; the tooltip gives passengers and cargo.
  - **Seaports:** the USACE port areas of the pillar's county file (2024 tons; container TEUs from BTS, 2023) of 1M+ short tons, excluding land ports. Shown at the hand-placed terminal points of `regions/pillars/infrastructure_ports.csv` where the port has them, else at a point inside its NTAD principal-port area (names matched on their distinctive words). A diamond sized by tonnage; ports of 10M+ tons are labelled.
- **Economy**
  - **Business centres:** `regions/metros/build_job_centres.py`, from LODES 8 workplace jobs, 2024 (Michigan 2021), by tract. Tracts of 4,000+ jobs per km2 of land and 300+ jobs, connected on land, form a centre when they hold 10,000+ jobs. A centre of over 150,000 jobs is split at its peaks: at 1.5x up to 7.6x the density, the first factor giving two or more centres, with the rest of its tracts joining the nearest peak. This keeps Midtown, Midtown South and Lower Manhattan apart. A metro with no centre takes its largest cluster at half the thresholds. A local review named all 490 centres (`job_centre_names.csv`, by top tract). Each metro has one CBD; where the largest centre is a medical or university campus, the downtown is the CBD (Albuquerque, El Paso, Riverside, St. Louis, San Diego, Nashville, Rochester, Durham and others). The review also dropped 9 artefacts of headquarters reporting (school-district offices recording staff who work across the district; Northwell Health at Manhasset). The result: 490 centres in 110 metros (110 CBDs, 77 major centres of 50,000+ jobs, 303 centres), holding 24.3M of the covered metros' 112M jobs. Shown as dashed outlines and points sized by jobs; CBDs and major centres are labelled. Remaining LODES caveats: home-care agencies inflate some Brooklyn and Bronx centres, and payroll firms Burbank's.
- **Labels:** one pass places point labels by priority (CBDs, airports by passengers, major centres, ports by tonnage) and hides any that would overlap one already placed; it reruns on every zoom.
- **Legend:** compact rows by group, listing only the classes present in the metro.
- **Files:** `regions/atlas/build_map_layers.py` writes `layers/<cbsa>.json` (urban, water, institutions, centres, airports, ports) and two kinds of bundles of metros in CBSA order: `layers/land-<nn>.json` (parks, about 2.5 MB each) and `layers/lines-<nn>.json` (highways and rail, `{cbsa: {roads, rail}}`); each metro's main file names its bundles (`land_file`, `lines_file`). Published under `data/places/layers/`; the bundles keep the app under the artifact's 511-file limit. `--transport-only` rebuilds only the transport layers and the institutions split, keeping the other layers. Coordinates are rounded to 4 decimals after simplifying. The FAA airport layer sometimes answers with nothing under load; the build stops rather than write metros without airports.

## Extraction at the wells (2026-12-07, atlas v249)

Energy & Resources' extraction component no longer uses BEA's county GDP, which booked much of oil and gas at company
offices (Harris County held 5.8% of US extraction GDP, as much as Midland, from mostly office jobs).
`regions/pillars/build_extraction.py` (in `make tech`, after `apply_review_b.py`) keeps BEA's 2025 state totals by
subsector (SAGDP2) and places them within each state:
- **Oil and gas extraction (211) and support activities (213)** by each county's 2025 oil and gas output value: oil and
  condensate at the US crude first purchase price ($63.41/bbl) plus gas at Henry Hub ($3.52/MMBtu), EIA.
- **Mining except oil and gas (212)** by county QCEW private NAICS 212 jobs; the 85% of county cells that are suppressed
  share the state's undisclosed jobs by their establishments.
- A state with no county output keeps BEA's county shares for that part (Illinois, Indiana, Nevada's support activities
  and other small amounts, $1.7B in all).

County output comes from the state agencies where a script can read their county figures: Texas RRC (the six 2025
monthly county PDFs still findable, January to May and July: their sum sets the shares), North Dakota DMR, Colorado
ECMC, Pennsylvania DEP (well records), Wyoming WOGCC, Utah DOGM (all 2025) and CalGEM's 2024 annual report; Alaska from
EIA (North Slope Borough 98%, Kenai Peninsula the rest). Elsewhere it is EPA's GHGRP Subpart W, reporting year 2023 (the
latest in Envirofacts): each operator-basin's oil and gas sold, shared among its counties by producing wells. That covers
New Mexico (its county report sits behind a human-verification page), Louisiana (its site moved to a host not reachable
here), Oklahoma (production is kept by the Tax Commission), West Virginia, Ohio and the smaller producers. Federal
offshore production is outside BEA's state totals, so nothing offshore is placed on land. Atlas units within a county keep
the county's keyed split, scaled to the new value. New fields: `og_val` (oil and gas output value, $ million) and
`extraction_detail.json` (county output, old and new extraction GDP, source).

Results: oil and gas output $369B in 650 counties. Harris County's extraction falls from $23.2B to $0.4B, Oklahoma
County's from $2.1B to $0.04B; Martin ($22.2B), Midland ($21.2B), Reeves, Loving and Weld lead. Houston's Energy &
Resources points fall from 50.2 to 36.8 (refining and power remain), Midland rises from 20.5 to 22.6, Odessa from 5.6 to
7.2. The metro profiles, re-run from the stored centres, change for 8 CBSAs (Houma and Morgan City, LA, the Gulf service
bases, leave the energy profile).

## Review fixes B: methods (2026-12-05, atlas v248)

From the five-reviewer audit; the two owner decisions are marked. Pillar files are converted in place by
`regions/pillars/apply_review_b.py` (after `dissolve_innovation.py`, in `make tech`), except Professional Services, whose
builder changed.
- **Regional jobs per metro (Health Care 3.3, Professional Services 1.1).** The excess over the benchmark rate is now
  computed for each CBSA (its jobs less the rate for its whole population; counties outside a CBSA on their own) and
  shared among its counties by their jobs in the sector, then to pieces and subareas the same way, so points still add up.
  County by county, a suburb with a hospital or an office park earned regional jobs for serving its own metro while the
  core county lost them to the suburbs' deficit. Health: 1.65M regional jobs (3.01M county by county); New York 88.5
  (73.6), Chicago 20.1 (24.7), Dallas–Fort Worth 14.0 (18.5). These two pillars are already benchmarked against size, so their
  size-adjusted headline adjusts that component a second time; the registry says so.
- **Federal lab staff out of Professional Services.** Privately run FFRDCs (Sandia, Los Alamos, Livermore, Oak Ridge,
  Idaho, Pacific Northwest, NREL, MITRE, Aerospace, RAND and others) report their staff in NAICS 5417; they count in
  Government & Defense through the labs. Staff = the operator's FY2025 contract dollars by county ÷ $330,000, taken out
  of R&D jobs and pay (65,000 jobs). University-run labs (JPL, Lincoln, LBNL, SLAC, SEI, APL) are left as they are: their
  staff are on university payrolls. Los Alamos, Bernalillo and Benton WA fall to near zero; Washington 77.6 (70.9), New
  York 120.4 (132.1).
- **Contracts (Government & Defense 3.2; owner decision: exclude 31–33, 51, 54).** Contract obligations for
  manufacturing, information and professional, scientific and technical services are left out, since Manufacturing,
  Technology & Information and Professional Services count those industries' jobs: each county keeps its FY2025
  obligations less those sectors (USAspending by place of performance), at most its earlier value. $157B of $697B
  remains. Washington 102.9 (119.2); Dallas–Fort Worth 9.4 (28.7: aircraft contracts in Tarrant County).
- **Bank headquarters (Finance & Capital 1.2; owner decision: distribute).** Out of the score: a holding company books
  its banks' assets at its head office wherever they operate, and deposits already place the branches. Its 17% is
  shared in proportion: jobs 30.7, deposits 25.6, advisers 25.6, risk capital 18.1. Assets headquartered stay as context.
- **Skilled occupations by residence (Talent 3.2).** Employed residents in management, business and financial;
  computer, engineering and science; and health practitioner occupations (ACS 2020–24 C24010, tract sums: 50.4M, 31% of
  employed residents), like the degree holders. The OEWS workplace jobs were allocated from metros (a third of the
  points) and counted again what the jobs pillars score. Nothing is allocated now.
- **Metro profiles 3.0.** Each pillar's log shrunk intensity is standardized across the CBSAs of 100,000+ (Energy had
  about 30 times Talent's weight); those 397 CBSAs are clustered and the 528 smaller ones take the nearest centre; very
  small areas are pulled toward the typical 100k+ metro with κ = 0.25 point (was 1 point toward the national mix, which
  made most areas under 100,000 "Balanced"). k = 6..10 are all stable under resampling and their silhouettes move by up
  to 0.015 between seeds, so the data do not pick k; k = 8 is kept (it keeps the tech capitals apart from Command
  centers) and checked at each build (stable, and within 0.02 of the best stable silhouette). Rebuilds start from the
  previous centres (`centres_z`) and keep that solution when within 2% of the best fit. Names come from log-intensity
  centres; Command centers now has the highest Corporate Power after the tech hubs (1.20× against 0.92×), so it is no
  longer named by elimination. R² 0.49 against 0.11 for six size groups on the same measure; Balanced 446 CBSAs (546),
  counties 1,891 (2,440). New York joins Tech and knowledge hubs (borderline), Houston Command centers. No split within a
  CBSA profile is stable on its 100k+ members, so the CBSA profiles have no subtypes in this version. The re-clustered
  toggle is no longer offered for counties: county clusters (core counties, suburbs, rural counties) do not match the
  metro profiles, so their names misled (a "Resort" cluster of affluent suburbs at Tourism 0.58×).
- **Regions engine.** Each flow's link strengths are scaled to an average of 1 over its own links (they summed to 1, so
  each of contracts' 725 links weighed about 50 times a commuting link). The network files are frozen and keep their
  600 km cap; the method text says that long-range flows only shape links within it.
- **Extraction (not rebuilt).** BEA's extraction GDP is partly booked where oil and gas companies have offices (Harris
  County holds about as much as Midland). Placing it at the wells needs county production from about ten state agencies;
  the caveat is in the registry and the Energy panel.

## Review fixes A: interface (2026-12-05, atlas v247)

From the five-reviewer audit (bugs, colour and stale text; method changes are separate decisions):
- **Back button.** A new view, level or area adds a history entry; options after `!` replace it, and a view opened from a link or a Back step puts its link into canonical form without adding one (`Atlas.setHash(h, { replace })`). The old rule replaced whenever the new link only extended the old one, so choosing an area, a level or drilling down in the Metro Viewer left no entry. A link with no level means CBSAs; a menu choice keeps the level in use.
- **Corporate Power links.** At the metro-area level the pillar map writes `#cpi-metros-<cbsa>`: `#cpi-metro-<cbsa>` has always opened the company ledger and still does. The Metro Viewer's "open in a pillar" menu now includes Corporate Power.
- **Links keep the view.** The Metro Viewer writes Shade, Scale, Normalize and the similarity set after `!` (`s=`, `sc=`, `ni=`, `np=`, `ps=`); pillar views write the Size filter (`t=`) and the sort (`o=asc`); a measure picked from a panel updates the link and the display.
- **Composite** opens on Composite points (which follow the weights), not the metro profile.
- **Colour classes.** Skewed measures (the `q` flag, or any measure whose median sits in the outer 15% of its spread) get seven classes of equal counts, with a class of their own for zeros when common, and a stepped legend; before, a linear ramp put 80-99% of areas in its first fifth for 84 of 306 measure-level pairs. Community areas are classed among all community areas for every indicator (rates were classed on atlas units, which put 60-73% of a big city's areas in one class).
- **Colours.** "No value" is a distinct mid grey with a swatch in every legend; the diverging scales' 1× is a warm cream, apart from the land and outside greys. Every categorical palette (metro profiles, growth patterns, leading pillar, pillar types, megaregions and regions, the Metro Viewer's groups) differs by CIEDE2000 9 or more between any two categories under deuteranopia and protanopia, in light and dark mode (it was 0.3-5 for the worst pairs); Talent's leading-pillar colour is a hue, not grey. The Metro Viewer's sequential ramp is dark for low values in dark mode, as the pillar maps are. Control borders are 3:1 against the page, the menu shows a focus outline, and the selected area has a halo.
- **Text.** The version reads 3.0 (pillar expansion); the build date, commit and file sizes are stamped by `make app`; Home says 70 indicators; Universities & Research shows its data weights (58.8 / 6.2 / 35).
- **Types.** "Light activity" is tested on the area's own rate, before any specialization (the shrunk rate almost never fell under one half: 311 of 2,676 eligible counties in Universities & Research; now 2,676); "Mixed" reads "No clear specialization". Labels: State government (was State capital), Community and regional banking (was Banking headquarters), Port and border crossing (was Port); Infrastructure has no Broadband type.

## Pillar expansion, stage 7: Outcomes in three views (2026-12-05, atlas v246)

Outcomes & Opportunity is split into three outcomes views (registry `kind: outcomes`) over the **same data files** (`data/pillars/indices/counties.json`, `units.json`, `inputs.json`): nothing is rebuilt, and every rate is computed as before.

- **Prosperity** (keeps the ID `indices`, so its links still open): real median household income, median household income, real income per resident, poverty and child poverty, the transfer share of income, income inequality (Gini) and the households under $25,000 and at $200,000+, real average pay, pay ÷ annual rent, rent as a share of income, rent-burdened renters; population and the megaregions stay here.
- **Opportunity** (new ID `opportunity`): prime-age employment, labour force participation, unemployment, bachelor's degrees, upward mobility, net domestic migration and the talent attraction index.
- **Health & Resilience** (new ID `wellbeing`): life expectancy, health insurance, the six CDC PLACES adult health measures, and the resilience, growth-pattern and concentration-risk indices.
- **Viewer.** One data path for the three (the cross-pillar indices are computed for each from the same inputs); each has its own measure groups, overview (US figures for its measures) and area panel, and each panel links to the same area in the other two and in People & Migration. The bar's Outcomes entry is now a menu like Context.
- **Links.** `#indices…` opens Prosperity; one showing an Opportunity measure (`pemp`, `lfp`, `unemp`, `bach`, `mob`, `talent`, `nm`) opens Opportunity, and one showing a Health & Resilience measure (`le`, `unins`, the PLACES measures, `resil`, `gq`, `conc`) opens Health & Resilience. Settlement and USDA types still open People & Migration.

## Pillar expansion, stage 6: Public Finance (2026-12-05, atlas v245)

A new context view (ID `fiscal`, registry `kind: context`; described, not scored): what local governments raise and from whom, what they spend it on and what they owe. Built by `regions/pillars/build_fiscal.py` (`make fiscal`) from the 2022 Census of Governments finance file (individual unit file: 89,851 local governments, fiscal years ending by June 2022); written as `data/pillars/fiscal/counties.json`, `units.json` and `detail.json` (the ten largest governments of each county).

- **Item codes.** `regions/pillars/cog_items.py` groups the Census item codes: taxes (property, general and selective sales, income, other), current charges, miscellaneous revenue, aid from the federal government and the state, utility and liquor revenue; direct expenditure by kind (operations, construction, assistance, interest) and by function (26 groups); long-term debt at the start and end of the year, issued and retired; short-term debt. Revenue from other local governments (D codes) and payments to them (M, Q) are left out of an area's sums, so money passed between local governments counts once, as in Census's local totals. State governments are left out (not placeable). Insurance trust (pension) items are not in the public-use file.
- **Check against Census Table 1** (local governments, 2022): general revenue $2,173.3B (+0.2%), taxes $897.0B (+0.3%), property tax (+0.3%), state aid (0.0%), federal aid (+2.3%), utility revenue (0.0%), direct general expenditure $2,079.7B (+2.7%; the unit file is a later revision). Long-term debt $2,010.0B.
- **Placing governments on counties.** County governments, towns and townships, and special districts: the county Census places them in (special districts coded to New York City's county 061 spread over the five boroughs by residents). Municipalities: by their residents in each county part (ACS 2020–24 B01003, summary level 155), so New York City, Houston, Kansas City and the like are shared among their counties. School districts are matched by name to Census school district boundaries (2020 gazetteer, among districts with blocks in the government's county; one government over several boundaries, such as an elementary and a high school district, takes them all): 90.6% of school district revenue is matched (community college and intermediate districts are not matched on purpose). A matched district in several counties is shared by its 2020 block residents where blocks are read in all of them; otherwise it stays in its Census county.
- **County pieces and subareas** (the decision this stage owed, made 2026-12-05): municipalities, towns and townships, and matched school districts are placed by their 2020 block residents in each tract (block assignment files, place / county subdivision / school district); county governments, special districts and unmatched school districts by tract residents (2025 estimates). $914.6B of the revenue in split counties is placed by government boundaries and $564.5B by residents. Pieces and subareas add up to their counties exactly. Each government is counted (as one of the area's governments) where most of its residents are.
- **Per resident** uses residents in 2022 (county estimates, vintage 2025; pieces and subareas by their share of the county's 2025 residents), matching the fiscal year.
- **Measures.** Local taxes, property tax, general revenue, local spending, school, public safety, highway, hospital and health, and welfare and housing spending, long-term debt and utility revenue, each per resident; the property, sales and income tax shares of taxes; state and federal aid share of revenue; schools and construction shares of spending; the change in debt over the year; interest as a share of revenue; local governments per 10,000 residents. The area panel adds revenue by source, spending by function against the US, debt, the count of governments by type, and the largest governments in the area's counties.
- **Caveats** (in the registry and panel): where the state runs or pays for more services, local figures are lower; special districts serving a wider region (airport and transit authorities, hospital authorities, managed-care plans) count in their Census county, which can lift it well above its neighbours (Portage County WI holds Inclusa, a statewide managed-care plan; Arlington VA the Washington airports authority).

## Pillar expansion, stage 5: Mobility & Land Use (2026-12-05, atlas v244)

A new context view (ID `mobility`, registry `kind: context`; described, not scored): how people get to work, how long it takes, and how densely places are built. Built by `regions/pillars/build_mobility.py` (`make mobility`), written as `data/pillars/mobility/counties.json` and `units.json`.

- **Counts, summed from census tracts.** Workers 16+ by means of transportation (ACS 2020–24 B08301: drove alone, carpooled, public transportation, bicycle, walked, worked from home), aggregate travel time (B08013) with its denominator (workers not working from home, in tracts that report it), commutes of an hour or more (B08303 012+013 of 001), households and those with no vehicle (B08201). Tracts take their county and atlas unit from `regions/units/crosswalk_tract_unit.csv` (Connecticut tracts belong to planning regions) and their subarea from `regions/pieces/crosswalk_tract_subarea.csv`; tracts the ACS leaves out take their county's remainder. Also carried: population 2025 and land area (atlas components), covered jobs 2025 and transit trips and passenger miles (Infrastructure's files; transit is scored there, described here), and residents by settlement type (Outcomes). Whole-county units keep their county row; pieces and subareas add up to their counties (largest gap 0).
- **National figures.** 159.1M workers: drove alone 68.8%, carpooled 8.5%, transit 3.2%, walked 2.4%, bicycle 0.45%, worked from home 15.1%; mean commute 26.4 minutes; 8.6% of commutes an hour or more; 8.4% of households with no vehicle. County shares match `indicators_counties.csv` exactly.
- **Measures.** Worked from home, drove alone, carpooled, public transportation, walked or cycled, mean commute, an hour or more, households with no vehicle, transit trips per resident, residents per square mile, jobs per resident, residents in urban and dense suburban tracts, settlement type; and, moved from Talent, jobs filled by residents, resident workers who work here, commute regions (clustered) and commute regions (top destination).
- **Commuting flows** (LODES 2024, `data/pillars/labor/flows.json`, unchanged) are drawn and listed here; the area panel has the commuting section that was in Talent, and Talent's panel points to the same area in Mobility & Land Use. Talent no longer lists the four commuting measures.
- **Links.** `#labor…!m=jfr` (or `rwh`, `frc`, `creg`) opens Mobility & Land Use.

## Regions tool: moving a unit to a neighbouring region (2026-12-05, atlas v242)

- **Ways in.** A fourth map-click mode, "Moves a unit", and a "move" link on every member row of a selected region (anchors are marked instead) open a unit card: the unit's residents, its region and the share of its link weight that goes there, then every region the unit borders (shared county borders; Los Angeles pieces by their own adjacency), each with its share of the unit's weighted flow links (commuting, migration, patients and whatever flows are switched on) and a "Move here" button. The unit is outlined on the map (dashed).
- **What a move is.** A pin of the unit to that region's anchor, the mechanism "Pins to selected" already used: the engine puts pinned units where they are pinned after the flow assignment, and the stranded-piece rule leaves pinned units alone. The unit stays there while anchors and settings change, until "return it to automatic"; Undo reverses a move. Moving switches a community or benchmark start to anchors, like any edit.
- **Limits.** An anchor cannot be moved (remove it or make another unit the anchor first). In a top-down tier, regions of a different parent region are listed but cannot be chosen (the engine ignores such pins). In a bottom-up tier, built from whole regions of the tier below, moves are made in that tier.
- **Links.** Pins now go in the link for every tier (`-p` then, per tier, `unit:anchor` pairs joined by `.`, tiers by `_`), so moved units survive sharing and reloading; before, pins were dropped from links.

## Shared geography (decided and built 2026-11-29)

**Decisions** (2026-11-29):
1. The atlas geography is one unit across pillars. Every pillar view offers metro areas, subregions, districts and atlas units, beside counties, CBSAs, divisions and CSAs.
2. Until a pillar is rebuilt on atlas units, the pieces of split counties take its county values by allocation key, marked estimated.
3. Places becomes the **Metro Viewer**: a metro drill-down that later extends to subarea statistics.

**How it works.** `regions/atlas/build_atlas_geo.py` (`make geo`) writes `data/geo/units.json` (362 KB):
- **Units:** the 3,315 atlas units and their district, subregion and metro area.
- **Key shares:** for the 55 counties split into several pieces, the share of each key that falls in each piece.
- **Field map:** for every field of every pillar's county file (280 fields), the key that shares it:

  | Field type | Key |
  |---|---|
  | Workplace measures | LODES jobs or wage-weighted jobs by sector; QCEW and BEA as allocated by sector |
  | Government | the ACS-calibrated federal and state keys |
  | Residence measures | ACS counts summed from tracts; 2025 sub-county populations |
  | Land-based measures | land area |

  - **Exact fields:** 19 fields have a key that measures the same thing, so their piece values are exact (ACS demographic counts, adults with degrees).
  - **Points:** a piece's points are the sum of its component points, so pieces add up exactly to their county. All 280 fields were checked, with gaps under 2×10⁻⁶ and every pillar still at 1,000.
  - **Medians:** medians (median age, income, home value, rent) are not shared out; pieces leave them blank.
  - **Also keyed:** Labor's jobs by sector (one key per sector) and each pillar's detail classes.

  `data/geo/units-topo.json` (1.2 MB) holds the 3,237 unit shapes outside Puerto Rico, in the same TopoJSON form as the county file.

**In the pillar views** (`js/atlas-geo.js`, hooks in `js/pillar-view.js`):
- **Rows and shapes swap together.** Choosing an atlas level swaps every pillar's county rows for unit rows and the county shapes for unit shapes. Ranks, bubbles, profiles, comparisons and search then work unchanged on the atlas geography.
- **Not available at atlas levels:** the flow files are county to county, so flow layers, commute-region measures, flow regions, megaregions and commuting between compared areas are off. Every flow file gets empty atlas levels, so nothing breaks.
- **Panel note:** the panel says which of an area's units are keyed pieces.
- **Links:** `#labor-district-35620-D06`, `#finance-unit-36061-02`. A compared pair uses `~`.

**Fix (2026-11-29):** the 9 counties kept whole as a single piece (Pima, Contra Costa, Fresno, Kern, Gwinnett, DuPage, Fort Bend, Hidalgo, Pierce) had atlas unit IDs that are piece IDs, while their pillar rows are keyed by county FIPS. They had no pillar values at the atlas levels, so their districts, subregions and metros were short. They now take their county's row at share 1, and they are not marked as keyed.

**Known weakness of the keyed values:** facilities are keyed by the nearest sector, not placed. The pillars' detail files locate airports, ports, universities, plants and refineries only by county. For example, LA County's air passengers are shared by transportation jobs, so the San Gabriel Valley takes some of LAX. Rebuilding each pillar on atlas units removes this.

**Metro Viewer** (`js/metro-view.js`; data `data/places/`, `make places`):
- **Names and filters (2026-12-04, atlas v237–v238):** subregions are shown as "Sub-Metros" (`docs/specs/subregions-districts.md`). In the pillar views the Size filter has five tiers by 2025 residents: 1M+, 500k–1M, 250k–500k (new; it split 250k–1M), 50k–250k and under 50k.
- **Drill-down:** one of the 113 metro areas (the CBSAs of 500k+ and the rest of Puerto Rico; 58 of 1.0M+ until 2026-11-30), from the metro to its subregions (in the 26 of 2.5M+), districts and atlas units. Selecting an area gives a breadcrumb and its child areas; the map can be drawn at any level.
- **Area table sorting (2026-12-04, atlas v234):** the table's column headings sort the areas drawn by name (A to Z), residents or the measure picked in Shade by (highest first); a second click reverses, a third goes back to the areas grouped by parent. Areas without a value go last. Race and ethnicity shares are sorted only while "Compare by race and ethnicity" is on.
- **Map clicks (fix, 2026-12-04, atlas v234):** with an area selected, clicking another area on the map often did nothing. Every pointer move re-inserted the selected and the hovered shapes at the top of the map (two raised shapes always swap), and Chrome drops a click whose target was re-inserted between press and release. Shapes now move only when their order is wrong. The map's zoom also took any movement during a click as a pan; a click may now drift 5 pixels (10 for a tap).
- **Profile:**
  - each point pillar's points, summed from units, with their intensity (share of points over share of US residents) and a national rank among areas of the same kind;
  - the 70 indicators by layer, with tiers, and the area's settlement type (since 2026-12-01); race and ethnicity shares in a section of their own with a composition bar (since 2026-12-04), ranked and mapped like the other indicators unless "Compare by race and ethnicity" is off (see Race and ethnicity in the Metro Viewer), and a subarea's QCEW and BEA figures (the parent's, keyed) are greyed and not ranked;
  - a link that opens the same area in any pillar;
  - **most similar areas** (since 2026-12-01): the six areas of the same level, in any of the 113 metro areas, closest to this one across a chosen set of indicators. The sets are overall, economy, people and housing, and outcomes and health. Race and ethnicity were never used until 2026-12-04; since then overall and people and housing add the Hispanic, White, Black and Asian shares while "Compare by race and ethnicity" is on.
    - Each indicator is standardized over all areas of the level (z-scores; incomes, prices, density and jobs per employed resident on a log scale).
    - The distance is the root mean squared difference over the indicators both areas have, at least 80% of this area's.
    - Each peer shows its metro, its distance and the indicator on which it differs most. Clicking it opens it, in its own metro if need be.
    - Example: Chicago's West & Southwest Sides district comes closest overall to North Philadelphia, then Las Vegas.
- **Shading:** maps shade by any indicator or pillar, with two controls (since 2026-11-29), or by settlement type, a category with its own legend (since 2026-12-01).
  - **Normalize** (counts only: population, households, jobs, establishments, GDP, income, pillar points):
    - as published;
    - per resident (per 1,000 residents or dollars per resident; for pillars, intensity, the default);
    - per square mile (land area from `indicators.json`);
    - share of the area's metro.

    Rates, ratios, medians and changes are already normalized, so the control is off for them.
  - **Scale:**
    - *National* keeps the national classes: sevenths of a national reference set, so one value gets one colour in every metro, rural counties included.
    - *All metros* (since 2026-11-29) uses sevenths of the areas of the kind drawn in all 113 metro areas, so rural counties do not set the scale. For example, it uses New York's subareas against the 1,646 subareas and whole-county units in all metros, and districts against all 255 districts.
    - *Similar size* uses the same reference but only in metros of this one's size class: 1–2.5M (32 metros), 2.5–5M or 5M+ (11). For New York's subareas, income is shaded against the subareas and whole-county units of the eleven 5M+ metros instead of all of them.
    - *This metro* rescales to the areas drawn: sevenths of them, or seven equal steps when fewer than seven are drawn. It shows differences inside one metro.
- **Subareas** (statistics since 2026-11-29): a fourth level, Subareas, draws the 1,621 subareas inside the metros' county pieces and, since 2026-11-29, inside whole counties (since release 1.5.1, every county with two PUMA parts of 30k+ in a metro area of 500k+; release 1.5.3) (2020 PUMA parts), with smaller whole-county units drawn as themselves.
  - **Profile:** each subarea has the 70 indicators (tract sums where exact; QCEW and BEA keyed from its parent, a piece or whole county) and every pillar's points, each pillar placing its own sources in subareas. Each value is ranked among all 1,621 subareas.
  - **Drill-down:** the breadcrumb runs metro › subregion › district › unit › subarea.
  - **Pillar maps:** pillar views stop at atlas units.
- **Coverage:** the Metro Viewer covers 113 metro areas (since 2026-11-30; 58 before). Kern, Honolulu and Hidalgo, whose pieces lay outside the 1.0M+ metros, are now in it (Bakersfield, Urban Honolulu, McAllen); every subarea lies in a covered metro. The *Similar size* scale has a fourth class, 0.5–1M.

## Typologies release B: settlement, neighbourhood, jobs-housing and momentum types (2026-12-18)

Published as atlas v286-v287. Plan and decisions: `docs/specs/typologies-integration.md`; build: `regions/typologies/` (README there), `make types`
after `make atlas`.

- **Settlement type (nine classes)** replaces the six-class type in the Metro Viewer: urban, compact single-family (urban
  density, 75%+ single-unit homes, under 10,000 jobs per square mile), dense suburb (4,000-5,500 residents per square
  mile within 3 km), mid-density suburb (2,500-4,000), suburb, satellite town (a built-up tract in a 2020 Census urban
  area other than the metro's main one, under 250,000 residents and 20% of the metro), exurb, small town, rural. Built in
  `build_indicators.py`; the six classes remain in the indicator tables, Outcomes and Mobility.
- **Neighbourhood type** (community areas): 15 types from ACS 2020-2024 housing age, building type, ages and seasonal
  homes, plus jobs per employed resident and the settlement shares. The one typology built from context measures (an
  exception recorded in the plan); no race, ethnicity, birthplace, vote or religion field is read (checked by script).
- **Jobs-housing role** (community areas, sub-districts, districts): jobs per resident worker from LODES 8 OD 2024 with
  the payroll move; **work inside the area**: self-containment graded within each level.
- **Job momentum 2019-24** (community areas, sub-districts): LODES WAC 2019 and 2024 against the covered metros'
  +5.6%, seven grades, the sector group driving the change, and a flag where one tract holds most of the change.
- **Economic Base: Job momentum 2019-25** at every level, from the pillar momentum file (QCEW), against the nation.

### Click to filter (2026-12-18)
Published as atlas v288.
In the Metro Viewer, the legend of every categorical shade (settlement type and the Types group) lists its types as
buttons: clicking one greys out the other areas on the map and lists only that type's areas in the table; clicking it
again, or "show all", clears it. The business-centre functions and employment-district types in the map-detail legend
work the same way, showing only that function's centres or that type's districts. The pick is kept in the link (`c=`
for a shade's type, `cf=` for a centre function, `et=` for a district type) and cleared when the shade changes.

## Wrong-number fixes from the 2026-12-19 review
Published as atlas v289-v291 (133 files, 73 MB, in three parts).

Findings: `docs/reviews/2026-12-19/` (data and task-based reviews). All in `regions/atlas/build_indicators.py` unless noted.
- **Population change 2020-25**: a piece of a county without sub-county tract estimates took the whole county's April 2020
  base; it now takes its share by 2020 census population. Columbus +4.82% (was -2.43%), Springfield MO +5.31% (-11.27%),
  Charleston +11.21% (-7.46%), San Antonio +9.96% (+3.00%), Des Moines, Oklahoma City, Kansas City, Minneapolis, Tulsa, and
  their districts, counties and pieces.
- **Industry job shares**: withheld QCEW cells estimated from published totals (7,097 supersector cells, 24 private
  totals), so the big metros' shares are no longer blank; county pieces, sub-districts and community areas raked so
  shares add to 100% (54 community areas had been over 100%, one at 228%).
- **Personal income**: an area with residents but no income key (group quarters; the Suffolk tracts the ACS file leaves
  out) is blank instead of $0.
- **BEA combined areas** (Virginia county-city areas, Maui + Kalawao): shared among members as the pillars share them;
  Prince William, Maui and the other 48 units now have GDP and income.
- **Turnout**: blank, not 0%, where no votes are recorded (Puerto Rico); Connecticut's citizens of voting age mapped from
  2022 to 2020 tract codes (`regions/pillars/build_politics.py`), so its three metros have turnout.
- **Shares over 100%** (votes or congregations counted where residents are not: 34 religion, 80 turnout, 11 transfer
  shares) are left blank.
- **Local job momentum, Michigan** (`regions/typologies/local_momentum.py`): its 2019-21 change is carried to 2024 by the
  covered metros' 2021-24 change before grading; steep decline 9% of Michigan areas (was 22%) against 12% elsewhere.
- New checks in `check_indicators.py` (consistency): population change within 3 points of the two counts (plus a
  county's base-versus-count gap), industry shares adding to 100% within 1.5, no share over 100%.
- Not changed: Suffolk's 14 missing ACS tracts still share their county's remainder (flagging them is in the interface
  batch); Fulshear's one tract (70.5k) follows the city's estimated growth.

## Race rule wording (2026-12-19, owner's decision)
The five-reviewer pass found the home page and About saying race and ethnicity are "never used to rank or type places",
while the Metro Viewer has compared them (ranks, map shading, similar areas) since 2026-12-04 at the owner's decision.
Decision: keep the viewer as it is and fix the wording. The rule now reads: race and ethnicity never enter pillar points,
scores, indices, typologies or groupings; the Metro Viewer shows the census groups' shares and, while "Compare by race and
ethnicity" is on (the default), compares them like its other indicators; switched off, they are shown on fixed bands with
no rank and left out of similar areas. Changed: `atlas_app/js/atlas.js` (home, About) and two registry notes.
Amended the same day by the owner: **typologies may use race and ethnicity**; pillar points, scores, indices and
groupings still may not. No typology uses them yet. The home page, About, a registry note and the typology check
(`regions/typologies/check_typologies.py`, which still bars birthplace, vote and religion fields) follow the new rule.
Published as atlas v292.


## Interface fixes from the 2026-12-19 UX review

From `docs/reviews/2026-12-19/ux.md`:
- **Legend and map fit (H1):** the Metro Viewer draws its key before the map and fits the metro to the free space beside or above it, whichever draws the metro larger; the key is capped to the map's height and scrolls; method notes longer than a line or two sit behind "About this map"; a Hide/Show key button collapses it to its title (remembered; a filter in force keeps it open).
- **No page jump (H2):** a selection scrolls only the panel on desktop (`scrollIntoView` also scrolled the window) and the page itself no longer scrolls in the Metro Viewer above 860 px.
- **Phones (H3, H4):** one document scroll (the map takes 55% of the screen, the table and profile follow); toolbars fold behind "Map options" keeping their first control; the header description shows two lines until tapped; one finger scrolls the page and two pan and zoom the map (all three maps); controls are at least 32 px tall; the key is capped at 96 px.
- **Keyboard (H5):** Metro Viewer table rows (and the metro total) are focusable and open with Enter or Space; a keyboard pick moves focus to the profile heading; the selected area is named in the tab title and the status line, in the Metro Viewer and the pillar views (where focus also stays on the panel after a ranking link).
- **Contrast and palette (M1, M2):** badge and map-number text picks near-black or white by WCAG contrast; centre and district points get a dark ring with a light halo; Economic Base's "In step" grade is a darker warm grey (it merged with land outside CBSAs), and dark-mode Surging and Strong growth are further apart.
- **Table (M3):** headers, long names and IDs wrap, so the colored measure stays in view at 1440 px.
- **Bubble key (M4):** drawn at the bubbles' screen size (it was 5× too small when a view opened zoomed in).
- **Words (M7):** one control name, "Color by", in every view; the Metro Viewer's LODES momentum is "Local job momentum 2019–24 (LODES)", distinct from the pillars' QCEW 2019–25; Home and the registry say 82 indicators, 2,158 sub-districts and 13,681 community areas.
- **Search (L4):** a name with no match says so.
**Published** as atlas v301 (2026-12-20; 7 files). Not done in this pass: per-metro data bundles (M5), URL state model (M6), silent level/shade switch notes (M8), loading skeletons (M11), US spelling across all labels, and the Metro Viewer area search (L2).

## Find, compare and export (2026-12-20, task-based review batch 7)

- **Job change at centres and districts.** `regions/typologies/centre_change.py` sums LODES 8 workplace jobs (C000)
  over each business centre's and employment district's tracts in 2019 and the latest year (2024; Michigan 2021), as
  reported (no payroll adjustment in either year, so the change is like for like). 2,460 items, 1,644 grew; 51.32M to
  54.73M jobs (+6.6%). The map layers carry `j0`, `j1` (and `ey` when not 2024); map cards show the change.
- **Centres and districts list.** A metro's profile lists its centres and employment districts with type, jobs 2024,
  change and jobs added, sortable; a name marks the point on the map (turning its layer on).
- **One search box.** `regions/atlas/build_search_index.py` writes `data/search.json` (20,180 entries, 1.2 MB, loaded
  on first use): metro areas, sub-metros, districts, atlas units in metros, sub-districts, community areas, business
  centres and employment districts. Every word typed must start a word of the name, be one typo away from one (4+
  letters) or appear inside it (3+ letters); whole-phrase matches first, then larger areas. Arrow keys and Enter pick.
  Built by `make typologies`. The pillar views' search now takes partial names too (a name starting with the text, then
  a word starting with it, then any containing it; metro areas before counties).
- **Comparison.** "+ Compare" adds the area to a side-by-side table of up to five areas of any level and metro (pillar
  points and the 82 indicators); "Compare with most similar" adds the four nearest on the chosen similarity measures.
  The areas are kept in the link (`k=d.12420-D17~m.18140`, levels m, s, d, u, b, c). Keyed QCEW/BEA values of
  sub-districts and community areas are greyed.
- **Export.** CSV (UTF-8 with BOM, a source line at the end) of the area table (residents and the Color by measure),
  the comparison and the centres list; through the page's downloads capability where the atlas runs in claude.ai, else
  a browser download. "Copy link & citation" copies `<area> (<level> in <metro>). Metro Economic Atlas, Metro Viewer,
  <version>, built <date>. <atlas link>#<view> (accessed <date>).`; the link is the published atlas's address plus
  this view's hash.
- Published as atlas v302-v303 (2026-12-20); the page now declares the downloads capability (runtime contract 0.2.111).
- Still open from batch 7: a job-access measure, margins of error on screen.


## Metro Viewer: make-up bars, hover outlines and centre views (2026-12-21)

Owner's request: bar charts for categorical values in the info pane, outlines when hovering over business centres
and employment districts, and different views for them. Drafted with options on a review page
(https://claude.ai/artifact/CFg81DtSy37SAzfHE1mvmH); the owner chose make-up option A and hover option B.

- **Make-up of this area** (profile, every level above community areas): one stacked bar per typology, with each
  type's share and the metro's share below it: residents by neighbourhood type, settlement type and jobs-housing role,
  and jobs by local job momentum 2019–24. Each community area counts once with its own type, weighted by 2025
  residents (2024 jobs for momentum). Clicking a type shades the community areas by it, showing that type only.
- **Hover outlines:** a business centre's or employment district's area is drawn only while it is hovered, tapped or
  picked from the centres list (the map otherwise shows the points alone).
- **Colour by** (map key, Economy row): type (default), job change 2019–24, or the share of jobs in office &
  professional, health, education & government, retail & visitor or industrial & logistics work, plus the high-pay
  share (LODES SE03) for centres. Area colours fade while a view is on; hover cards give the value; the view is kept
  in the link (`wv=`). The sector shares are a new `sx` field in the centre and district map layers
  (`regions/typologies/layer_features.py`, centres from `centre_features.csv`, districts from
  `employment_districts.csv`), rebuilt with `build_map_layers.py --typologies-only`.

Published as atlas v344 (55 layer files) and v345 (the other 56 layer files, index.html, metro-view.js, registry,
manifest), 2026-12-21.

## Metro Viewer: profile first, Lists, centre picks from the map (2026-12-21)

Owner's request: "move the 'profile' above the unit list. Allow selection on list from clicking business centers or
employment districts on map. Add Lists feature which includes the stacked bar charts to compare multiple metros at once."

- **Panel order:** metro header, then two tabs (Profile, Lists), then the list of areas ("Districts in this metro" and
  so on, with its CSV download, whose button had lost its handler and now works). Picking an area scrolls the panel to
  the tabs.
- **Centres and districts in every profile:** below the metro, a profile lists the business centres and employment
  districts whose point lies inside the area (d3.geoContains on the area's shape). A centre or district clicked on the
  map opens the list, marks its row and scrolls to it: the selected area's list when the point is inside it, else the
  metro's (the profile switches to the metro).
- **Lists:** many areas' make-up bars side by side, one typology at a time (neighbourhood type, settlement type,
  jobs-housing role, local job momentum). Areas: all metro areas, by size class (2.5M+, 1-2.5M, under 1M), the
  sub-metros or districts of this metro (with the whole metro as a reference row), all sub-metros, all districts, or the
  areas in the comparison. Sort by residents, jobs, name, or the share of any type (click its swatch). A name opens the
  area on the map. CSV download. In links as `ls=<areas>.<typology>.<sort>`.
- **Data:** `data/places/makeup.json` (`regions/typologies/build_makeup_json.py`, in `make types`): for 111 metros,
  122 sub-metros and 634 districts, community areas, residents, jobs and the shares by type, weighted by 2025 residents
  (2024 jobs for momentum), the same sums as the profile's bars. 218 kB.

Published as atlas v346 (index.html, metro-view.js, makeup.json, registry, manifest), 2026-12-21.

## Settlement type: Dense urban; the area list in its own tab (2026-12-21)

Owner's request: "add a 'Dense Urban' or 'Urban Core' settlement type; move units (e.g. Districts/Sub-Metro level
selected) to another tab in the info pane between Profile and Lists".

- **Dense urban** (owner's pick of four cuts shown with their counts): a tract urban with 15,000+ residents per square
  mile in its 3 km neighbourhood (`tract_sources.area_density`), and not compact single-family. The settlement type now
  has ten classes (`regions/typologies/settlement_v2.py`); in the covered metros Dense urban holds 13.7M residents (29%
  of what was Urban): New York 8.9M, Chicago 1.2M, Los Angeles 1.2M, then Boston, San Francisco, Philadelphia,
  Washington, Seattle, Miami, Honolulu and a campus area of Madison. 968 community areas move from Urban to Dense urban
  (6 others change class as Urban splits). Rebuilt: `settlement_v2_tracts.csv`, the indicator tables (only
  `settlement2_type` changes), the community files and `makeup.json`; `check_typologies.py` now expects ten classes.
  The viewer's ramp is ten evenly spaced viridis stops (densest darkest). The six-class type inside the geography
  build, Outcomes and Mobility is unchanged.
- **Panel tabs:** Profile, the areas at the map's level (the tab is named after it, e.g. "Districts 24"), Lists. A row
  click opens its profile. In links as `tb=areas`.

Published as atlas v347 (57 data files) and v348 (60 data files, index.html, metro-view.js, registry, manifest), 2026-12-21.

## Metro Viewer: vote, race and income in the make-up; the centres list reworked (2026-12-25)

Owner's request: click again to de-select a make-up filter; political leaning by community area (graduated); race
(composite); income (composite and graduated). Mocked up first (https://claude.ai/artifact/ExWJM5mjAMAsNy6ym9EuUe,
`docs/mockups/makeup-proposals.html`); the owner chose income graduated only, and all four list changes proposed for
business centres and employment districts.

- **Click again to clear:** the active make-up chip is marked; a second click clears the filter and keeps the map
  shaded by the whole typology. Race chips toggle the shade by that group's share and, clicked again, restore the
  shade that was on before.
- **2024 presidential vote** (graduated): residents by their community area's 2024 margin in seven bands (R+30 or more
  to D+30 or more), with the area's own margin beside the title. A band shades and filters the community areas.
- **Race and ethnicity** (composite): the area's residents by group (Hispanic, White, Black, Asian, other and two or
  more), summed over its community areas from the ACS 2020–24 shares already in the atlas. A group shades the community
  areas by its share. A value only: race never enters points, scores, indices or groupings.
- **Community areas by median household income** (graduated): residents by their community area's median household
  income in six bands (under $50k to $200k or more).
- **Bands as a colour:** the two graduated sets are also in the map's Colour by menu ("Bands": 2024 presidential margin,
  median household income), at every level, each area by its own value (`GK` in metro-view.js).
- **Business centres and employment districts:** a bar of their jobs by type whose chips list and map only that type
  (click again to clear; the map filter is the key's own `cf=`/`et=`); a line giving the share of the area's LODES 2024
  jobs in the centres and in the districts listed; the last column follows the map's Colour by (jobs added, or the
  sector share shown); hovering a row outlines it on the map and ⤢ frames it; the first ten rows, with "Show all".
  The CSV download was already there.

All from data the viewer already loads; no new files.

Published as atlas v410 (index.html, metro-view.js, registry, manifest), 2026-12-25.

## Metro Viewer: indicator colour ramps; local job momentum at every level (2026-12-25)

Owner's request: "For Context and Outcomes indicators in Metro Viewer, propose indicator-specific color ramps. Carry Local
job momentum to higher atlas levels." Mock-up: `docs/mockups/indicator-ramps.html` (built by `build_ramp_mockup.py`).

**Ramps** (`metro-view.js` `shadeRamp`, `FIXED`). The colour says what an indicator means; classes and scales are unchanged.
- Outcomes, two options with a toggle in the map key ("by direction" / "above or below the middle", `or=mid` in the link):
  - A, the default: better-when-higher measures (median and per capita income, income per resident, $200k+ households,
    bachelor's degrees, labour-force participation, prime-age employment, life expectancy, upward mobility) pale to deep
    teal; hardship measures (poverty, child poverty, transfer income, under-$25k households, unemployment, uninsured, rent
    burden, the six CDC PLACES measures) pale to deep red.
  - B: one purple-neutral-green ramp over the same seven classes, green better off, whichever way the measure runs.
- Fixed bands where a value has a natural middle: population change 2020-25 at zero (below −5%, −5 to −2, −2 to 0, 0 to
  2, 2 to 5, 5 to 10, 10% or more; purple loss, green gain); jobs per employed resident at one (0.35, 0.5, 0.8, 1.25, 2, 4;
  jobs-housing role colours).
- Subject hues: housing (home value, owner share) amber gold (brown at first; changed at the owner's request); ages and foreign-born plum; parks green; institutional land
  slate; getting to work indigo; industry shares dark cyan; Gini and turnout purple; religion sienna; weekly wage and GDP
  per job on the teal. Race shares in their make-up bar colours (fixed bands kept when comparisons are off); settlement
  shares in their settlement-type colours, darkened to at most L* 45 at the deep end.
- Unchanged: counts and their normalized forms, pillar points and the typologies keep their colours; the presidential
  margin keeps its red-blue bands.
- Dark theme: each sequential ramp runs from a dim version of its deep colour up to its pale one.
- Accessibility (`docs/mockups/ramp_a11y.py`, report in `ramp_a11y.txt`): every ramp in light and dark, normal vision and
  simulated protanopia, deuteranopia and tritanopia (Machado et al. 2009). Sequential ramps keep neighbouring classes at
  least 6.2 CIEDE2000 apart under every simulation. The proposed brown-teal (change) and orange-teal (outcomes B)
  diverging ramps fell to 17 between their ends (protanopia) and 5.9 between neighbours, so both use purple-green
  (ends 35+, neighbours 12.8+). Pairs that look alike under colour-vision deficiency (housing amber and parks green,
  teal and industry) are never on one map.

**Local job momentum** (`regions/typologies/local_momentum.py`): the same LODES 8 tract jobs (2019 and 2024) summed into
every district (650), sub-metro (137), metro (111) and atlas unit (3,498, nationwide), graded against the covered metros'
+5.6%. Puerto Rico has no LODES file and Alaska no 2019 file. An area whose tracts end in different years (a metro reaching
into Michigan, whose latest file is 2021) carries each tract to 2024 by the covered metros' change before summing.
Community-area and sub-district results are unchanged byte for byte. `types.json` carries the new levels; the shade works
at every level and the profile shows the grade; `check_typologies.py` checks the counts.

Published as atlas v411 (index.html, metro-view.js, types.json, registry, manifest), 2026-12-25.

**Reverse toggle (2026-12-25).** Owner: "What if the user could flip a toggle for it? Would need to be very compact." The
map key's ⇄ button, after the swatches, reverses any one-way ramp (counts' blue, pillar points, the indicator ramps), so a
viewer in the dark theme can have dark = high (or pale = high in the light theme). Default unchanged: deep = high in the
light theme, bright = high in the dark one. Hidden for diverging, fixed-band and vote colours and outcomes option B. Kept in
the browser (`localStorage` `mv-ramp-rev`), not in links.
Published as atlas v412 (index.html, metro-view.js, registry, manifest), 2026-12-25.

## Metro Viewer: the CSA level (2026-12-27, owner's decision)

The owner asked for conurbations; CSAs come first, flow regions are on hold (draft in `regions/pilot/csa_regions/`, mock-up in `docs/mockups/csa/`). The owner's choices on the mock-up: build the CSA level, show outer member areas at county level, show all 76 CSAs.

- **Data.** `regions/metros/build_csas.py` reads OMB's July 2023 delineation (list 1) and writes `regions/metros/csa_counties.csv` (every county of every CSA that holds a covered metro, with its atlas units) and `regions/metros/csas.json` (served as `data/places/csas.json`: each CSA's members in order, covered metros first, and the outer member areas' unit outlines). 76 CSAs hold one of the 113 covered metros (12 hold two or more); 17 covered metros are in no CSA. `build_indicators.py` adds a `csas` level: a CSA's figures are sums over all its atlas units, outer members included, like every other level. `make atlas` runs `build_csas.py` first.
- **Viewer.** The picker lists the metro areas, then the CSAs (largest first). A CSA opens like a metro area, with id `C` + its OMB code (links `#metro-C408`, `#metro-C408-district`…). It adds a **Metros** level (its covered members, one shape each, and its outer member areas as atlas units); Districts, Atlas units, Sub-districts and Community areas show the covered members' areas plus the outer areas as whole counties; Sub-Metros is off (open a member metro for those). The profile lists the member areas (covered metros open on their own; outer areas link to their atlas units); a covered metro's profile names its CSA with a link. Indicators and pillar points (summed from atlas units) are ranked among the 76 CSAs, and the most similar areas are CSAs. Make-up bars cover the covered metros' community areas only. Map detail (centres, districts, water, lines) is the covered members' files merged. Lists and the pillar views have no CSA level.
Published as atlas v456 (csas.json, indicators.json) and v457 (metro-view.js, registry, manifest), 2026-12-27.
