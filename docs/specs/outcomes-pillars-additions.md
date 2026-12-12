# Outcomes and pillar additions (proposed 2026-12-12)

Owner decision, 2026-12-12: build all of the additions below. Order follows the plan's theme list (Outcomes &
opportunity, Global connections, Energy and data-center pipeline, then small-business lending), with the cheapest
deepening of existing views first inside each stage.

**Status: Stage A partly built (2026-12-12: three of six measures) and Stage B built (2026-12-12; shortage areas and three SVI themes added later the same day; see the source checks under each stage). Stage C built (pillar versions Health Care 3.4, Professional Services 1.2). Stage D built without H-1B (Global connections 1.0). Stage E built without the interconnection queues (Energy & Resources 4.3, context fields). Stage F built without bank (CRA) lending (Finance & Capital 1.3, context fields). Stage G built as pillar job momentum (owner decision), not 2019 points.** Every source below was named from memory and has not been opened; each stage starts by checking
its sources against primary pages (publisher, file, vintage, geography, license), as the county-pieces checks did.
Building needs the raw-data cache (`make ... CACHE=`) and the hosts listed per stage.

## Rules that do not change

- Every field is summed from 2020 census tracts where the source has tracts or points; county-only sources are shared
  to tracts by the field's allocation key (`docs/specs/allocation-keys.md`) and flagged as county-level in the panel.
- Outcomes views are rates and medians, not points; pillars keep 1,000 conserved points. A new pillar component
  changes its pillar's weights, so each one is a versioned pillar release with its old and new weights recorded.
- Context and outcomes measures never enter pillar points, typologies or the community grouping.
- Race and ethnicity fields of any source are not read.
- Each stage ends with `make check-app` and `make test` (desktop and phone) passing, then one atlas release.

## Stage A: Opportunity and Prosperity (outcomes)

| Measure | View | Source (to verify) | Geography | Hosts |
|---|---|---|---|---|
| Economic connectedness (friendships across income) | Opportunity | Social Capital Atlas (Chetty et al. 2022), county and ZIP files | ZIP to tracts by residents; county where ZIP is missing | `data.humdata.org` |
| Teens not in school or work (16–19) | Opportunity | ACS 2020–24 B14005 (verified 2026-12-12: the table covers ages 16–19 only, not 16–24) | tracts | `www2.census.gov` (allowed) |
| Childcare price as a share of median family income | Opportunity | DOL Women's Bureau National Database of Childcare Prices | county | `www.dol.gov` |
| Test-score achievement and growth | Opportunity | Stanford Education Data Archive (SEDA) county pooled estimates | county (school districts later) | `edopportunity.org`, `stacks.stanford.edu` |
| Owner cost burden (30%+ of income) | Prosperity | ACS 2020–24 B25091 | tracts | allowed |
| Eviction filing rate | Prosperity | Eviction Lab (Princeton): tracking-system and county estimates | county where covered; missing elsewhere, said in the panel | `evictionlab.org` |

**Stage A release (2026-12-12): atlas v275** with the three measures that could be built: teens 16–19 not in school or work and economic connectedness (Opportunity), cost-burdened homeowners (Prosperity). check-app 32/32; page tests 44/44 at 1440 and 390 px. Childcare prices, SEDA and eviction filings wait on the source checks below.

### Stage A source checks (2026-12-12)

| Source | Result |
|---|---|
| ACS B14005, B25091 (`www2.census.gov`, 2020–24 table shells) | Verified and built. B14005 covers ages 16–19 only; the measure is teens 16–19 not enrolled and not employed. B25091: owner households paying 30%+ of income on housing costs, with and without a mortgage, of those with the share computed. |
| Social Capital Atlas (`data.humdata.org`, dataset `social-capital-atlas`) | Verified and built. Data for Good at Meta, release 2022-07-31; county and ZIP files (`ec_county`, `ec_zip`, weight `num_below_p50`); Meta dataset licence: use and redistribution allowed if the licence goes with the data, no re-identification; no race fields. ZIP codes read as 2020 ZCTAs, shared to tracts by residents in the overlap, shifted to the county file as for upward mobility. |
| DOL National Database of Childcare Prices (`www.dol.gov`) | Not built: the site's CDN answers automated requests with "Access Denied" (2026-12-12). Not worked around. Needs a manual download into the cache, or another official copy. |
| SEDA (`edopportunity.org`) | Not built: version 6.0 (2009–2019) and 2025.2 (2022–2025) are behind a data use agreement that requires an email address and forbids publishing the data "in full or in part" without the project's explicit permission, and commercial use. Needs the owner to request permission. |
| Eviction Lab (`evictionlab.org`) | Not built: the site's CloudFront answers automated requests with "Request blocked" (2026-12-12). Not worked around; terms not yet read. |

## Stage B: Health & Resilience (outcomes)

| Measure | Source (to verify) | Geography | Hosts |
|---|---|---|---|
| Premature death (years of potential life lost before 75) | CDC WONDER underlying cause of death, 2018–2024 pooled | county; small-count suppression left blank | `wonder.cdc.gov` |
| Deaths of despair (drug, alcohol, suicide) per 100,000 | CDC WONDER, same pooling | county | `wonder.cdc.gov` |
| Primary-care shortage areas (share of residents) | HRSA Health Professional Shortage Areas | HPSA areas to tracts | `data.hrsa.gov` |
| Low food access (share of residents) | USDA ERS Food Access Research Atlas | tracts | `www.ers.usda.gov` (allowed) |
| Social Vulnerability Index | CDC/ATSDR SVI 2022 | tracts; recomputed from components for larger areas | `svi.cdc.gov`, `data.cdc.gov` |

SVI includes a racial and ethnic minority theme: leave that theme out (race rule) and say so in the panel.

**Stage B release (2026-12-12): atlas v276** with four measures: premature death (years of life lost before 75), drug overdose deaths and suicides (County Health Rankings county rates) and low food access (ERS SRAM, 2020 tracts), in Health & Resilience. check-app 32/32; page tests 46/46 at 1440 and 390 px. Primary-care shortage areas and SVI wait on hosts.

### Stage B source checks (2026-12-12)

| Source | Result |
|---|---|
| Premature death, overdose and suicide deaths | Built from County Health Rankings & Roadmaps' supplemental release of 2026-03-25 (already fetched for life expectancy; codebook checked) instead of CDC WONDER, whose API serves national figures only: v001 years of potential life lost before 75 per 100,000, age-adjusted (NCHS 2021–2023; suppressed under 20 deaths), v138 drug overdose deaths per 100,000 (2021–2023), v161 suicides per 100,000, age-adjusted (2019–2023). Only the raw-value columns are read, not the race columns. County figures shared by residents and flagged as county figures in the panel. Overdoses and suicides are shown separately: the source has no alcohol-induced deaths and the year windows differ, so no combined "deaths of despair" figure. |
| Low food access | Built from the ERS SNAP-authorized Retailer Access Map (Food Access Research Atlas, initial release July 2026), which replaces the 2019 atlas and is on 2020 tracts: residents beyond 1 mile (urban) or 10 miles (rural) of a SNAP-authorized store ÷ 2020 census residents; tract sums. The file's low-income counts add to 71% of residents, far from ERS's usual low-income share, so the low-income variant is not used until that is explained. Race columns not read. |
| HRSA primary-care shortage areas (`data.hrsa.gov`) | Not built yet: host not allowed in this environment. |
| CDC/ATSDR SVI 2022 (`svi.cdc.gov`) | Not built yet: host not allowed in this environment. |


### Stage B, second part: shortage areas and social vulnerability (2026-12-12, hosts allowed)

| Measure | Checked source | Result |
|---|---|---|
| Primary-care shortage areas | HRSA Data Warehouse, `HPSA_CMPPC_SHP.zip` (primary care HPSA components, current, with shapes) and `BCD_HPSA_FCT_DET_PC.csv` | **Built.** Geographic HPSAs only (types "HPSA Geographic" and "HPSA Geographic High Needs", status Designated or Proposed For Withdrawal, which stay designated until withdrawn): 6,017 component shapes (counties, county subdivisions, tracts) of 1,381 HPSAs. A tract counts when its 2020 internal point (Gazetteer) lies inside; 9,566 tracts, 10.2% of residents nationally. Population HPSAs (low-income, Medicaid, migrant, homeless groups) and facility HPSAs are left out: they cover only part of an area's residents. |
| Social Vulnerability Index | CDC/ATSDR SVI 2022, US tract file (`SVI_2022_US.csv`, national percentile ranks) | **Built, three of four themes.** Theme 1 (socioeconomic status), theme 2 (household characteristics) and theme 4 (housing type and transportation), as national tract percentiles averaged by residents (E_TOTPOP); 83,342 tracts (778 without ranks). **Theme 3 (racial and ethnic minority status) and the overall rank, which includes it, are not read**, under the atlas rule that nothing is mapped or ranked by race (as for FEMA's SOVI score, 2026-12-01). Connecticut's 2022 tract codes are moved to 2020 codes. |

Published as atlas v281 (2026-12-12). Built in `regions/atlas/outcome_sources.py` (`hpsa_primary_care`, `svi_themes`) and `build_indicators.py` (`hp_pop`, `hp_in`, `svi_w`, `svi1_s`, `svi2_s`, `svi4_s`), then `build_outcomes.py`; the Health & Resilience view adds four measures (residents in a primary-care shortage area; SVI socioeconomic, household and housing-transportation themes, 0-100) and panel cells. Webb County, Texas: 58% of residents in a shortage area, socioeconomic theme 80 (US 49).

## Stage C: deepen thin pillars (new pillar versions)

| Pillar | Component | Source (to verify) | Hosts |
|---|---|---|---|
| Universities & Research | NIH awards by performing institution; NSF awards | NIH RePORTER (ExPORTER files), NSF award files | `reporter.nih.gov` (allowed), `api.reporter.nih.gov`, `www.nsf.gov` (allowed) |
| Health Care | Hospital beds and inpatient capacity | CMS Provider of Services file (hospitals) | `data.cms.gov` (allowed) |
| Professional Services | Third component (proposal: professional business formation or exports of services) | to choose at the stage start | — |

### Stage C decisions and build (2026-12-12)

- **Universities & Research: no change.** NSF HERD university R&D already includes federal (NIH, NSF) funding, and the nonprofit component already takes NIH and NSF grants to non-university institutes; NIH/NSF awards by institution would count the same dollars twice.
- **Health Care 3.3 -> 3.4 (owner decision):** hospital beds (CMS Provider of Services: acute-care, children's, critical-access) return as a component at 10%, reversing the regroup's "beds are context"; the other weights scale by 0.9: regional health jobs 24.3, non-resident Medicare stays 24.3, physicians 12.15, life sciences 20.25, invention 9.
- **Professional Services 1.1 -> 1.2 (owner decision: both options):** regional jobs 35, regional pay 35, federal professional-service contracts 15 (USAspending FY2025 obligations, types A-D, by place of performance, NAICS 54 less 5415 and 541714, less the FFRDC operators' contracts: $118.1B of $143.2B; Government & Defense has left NAICS 54 contracts out since review B, so no dollar counts twice), larger firms 15 (establishments with 20+ employees, NAICS 54 less 5415 and 541714, County Business Patterns 2023: 63,841). Connecticut's old-county contract figures go to the planning regions by 2020 tracts; atlas units and subareas take their county's contracts and firms by professional jobs.
- Published as atlas v277 (2026-12-12). Built by `regions/pillars/apply_stage_c.py` (in place, after `apply_review_b.py`); the Composite profiles are rebuilt (k = 8 still stable, 0.73; silhouette 0.159; 17 of 925 CBSAs changed profile). Largest moves in Professional points: Washington DC +31.7 (77.6 to 109.3), Huntsville +7.1, Pittsburgh +3.8; New York -23.7, Los Angeles -7.3, San Francisco -6.9, Chicago -7.4. Health Care moves are under 4 points (Boston -3.4, New York -2.7; Miami, Houston and Chicago up about 1).

## Stage D: Global connections (new context view, ID `global`)

| Measure | Source (to verify) | Geography | Hosts |
|---|---|---|---|
| International air passengers | BTS T-100 international segments | airports to counties | `www.transtats.bts.gov` (allowed) |
| H-1B approvals by employer location | USCIS H-1B Employer Data Hub | employer ZIP to tracts | `www.uscis.gov` |
| International students | IIE Open Doors (institution or metro tables) | institutions to tracts | `opendoorsdata.org` |
| Foreign-born and recent arrivals | already in People & Migration: linked, not duplicated | — | — |

### Stage D source checks and build (2026-12-12)

| Measure | Checked source | Result |
|---|---|---|
| International air passengers | BTS "AFF - T100 Segment Summary By Origin Airport" (data.bts.gov dataset `r495-tyji`, public domain), fields `outbound_international_1` and `inbound_international_1` (passengers on international segments, U.S. and foreign carriers), year 2025 | **Built.** 374 airports in the file; the 337 in the 50 states and DC with an FAA AIS point carry 256.3M passengers (JFK 34.2M, LAX 23.6M, MIA 23.5M); Puerto Rico, the territories and codes without an FAA point (3.6M) are left out. Airports are placed at their FAA points into atlas units and subareas. `data.bts.gov` (Socrata) was reachable, so `www.transtats.bts.gov` was not needed. |
| International students | IIE Open Doors (`opendoorsdata.org`) replaced by **IPEDS** 12-month enrollment 2023–24 (EFFY2024, all students, `EFYNRALT` U.S. nonresident and `EFYTOTLT` total; the race and ethnicity columns are not read) with HD2024 campus coordinates (NCES, public domain, every institution) | **Built.** 1.23M nonresident students of 25.8M (4.8%); Open Doors' institution tables are not an open download. Students count at the institution's main campus (online students included). |
| H-1B approvals | USCIS H-1B Employer Data Hub | **Not built:** `www.uscis.gov` is not reachable from the build environment. |
| Foreign-born | People & Migration | Linked both ways (the People panel's foreign-born cell links to the same area in Global connections; the Global panels link back). |

Published as atlas v278 (2026-12-12). Built by `regions/pillars/build_global.py` (`make global CACHE=`), writing `regions/pillars/global_{counties,units}.json` (fields `ipax`, `ipax_out`, `ipax_in`, `n_iair`, `istu`, `stu`, `pop`; all additive; counties are the sums of their atlas units). The view (`global`, Context, version 1.0) maps international air passengers per resident and in total, international students as a share of students, per 1,000 residents and in total; context only, never scored.

## Stage E: Energy and data-center pipeline (Energy & Resources)

| Measure | Source (to verify) | Geography | Hosts |
|---|---|---|---|
| Planned generating capacity by fuel | EIA-860M (monthly), planned units | plant coordinates | `www.eia.gov` (allowed) |
| Interconnection queue capacity (solar, wind, storage, gas) | Berkeley Lab "Queued Up" | county | `emp.lbl.gov` |

Data centres themselves have no public source (plan doc); the pipeline is shown as power, not as facilities.

### Stage E source checks and build (2026-12-12)

| Measure | Checked source | Result |
|---|---|---|
| Planned generating capacity by fuel | EIA-860M monthly generator inventory, `october_generator2026.xlsx` (released 2026-11-24; the December file was not yet out), sheets "Planned" (with plant coordinates) and "Operating" (planned retirement dates); public domain | **Built.** 288.5 GW at 1,810 plants in the 50 states and DC (Puerto Rico sheets left out): solar 122.4, gas 69.8, storage 65.2, wind 22.5, nuclear 5.0, other 3.6. Statuses P 100.3, L 62.9, T 26.7, U 53.6, V 27.4, TS 17.4, OT 0.2 GW; 98.4 GW under construction or built (U, V, TS); 202.2 GW due by the end of 2028; 79.8 GW of operating capacity has a planned retirement date. |
| Interconnection queues | Berkeley Lab "Queued Up" (`emp.lbl.gov`) | **Not built:** the host is not reachable from the build environment. |

**Decision (default, not scored):** the pipeline is context inside Energy & Resources, not a component. Planned projects often do not get built, and the clean-energy build-out component already scores capacity in service since 2021 or under construction (EIA-860 2025), so scoring the pipeline would count the construction part twice. Points and weights are unchanged; the version moves 4.2 -> 4.3 because the files gain fields.

Published as atlas v279 (2026-12-12). Built by `regions/pillars/apply_stage_e.py` (in place, after `build_extraction.py`; `make tech`), adding `pl_mw`, `pl_sun`, `pl_wnd`, `pl_bat`, `pl_gas`, `pl_nuc`, `pl_oth`, `pl_bld`, `pl_e28` and `rt_mw` (MW, additive) to the Energy county, unit and subarea rows. Generators are placed at their plants' coordinates into atlas units and subareas (the nearest unit of the plant's state when a point lies just outside); the three offshore wind farms go to their landfall, placed by hand: Coastal Virginia Offshore Wind (2.6 GW) at Camp Pendleton, Virginia Beach; Empire Wind 1 (0.8 GW) at the South Brooklyn Marine Terminal; Sunrise Wind (0.9 GW) at Smith Point, Brookhaven. Counties are the sums of their units. The view adds five measures (planned capacity, solar-wind-storage share, planned gas, share under construction, planned retirements) and a "Power pipeline" section in the area panel. The largest county pipeline is Carson County, Texas (16.1 GW, gas and nuclear).

## Stage F: Small-business lending (Finance & Capital)

| Measure | Source (to verify) | Geography | Hosts |
|---|---|---|---|
| Small-business loans by banks (count, $, under $100k share) | FFIEC CRA aggregate disclosure, county | county; shared by establishments | `www.ffiec.gov`, `ffiec.cfpb.gov` |
| SBA 7(a) and 504 loans | SBA FOIA loan files (borrower address) | borrower ZIP to tracts | `data.sba.gov` |

### Stage F source checks and build (2026-12-12)

| Measure | Checked source | Result |
|---|---|---|
| Bank small-business loans | FFIEC CRA aggregate and disclosure flat files (`www.ffiec.gov`) | **Not built:** the FFIEC site refuses automated requests (HTTP 403 on every page and file, as in step 4f); not circumvented. A manual download of the aggregate file (table A1-1, loans to small businesses by county) can be added later. |
| SBA 7(a) and 504 loans | SBA "7(a) & 504 FOIA" dataset on data.sba.gov (`FOIA_7a_FY2020_Present_asof_260930.csv`, `FOIA_504_FY2010_Present_asof_260930.csv`; quarterly, as of 2026-09-30; U.S. Government Works) | **Built.** Fiscal years 2024-2026 together: 202,575 7(a) loans, $100.5B (49% at $150,000 or less) and 18,644 504 loans, $21.5B (the CDC debenture), in the 50 states and DC; 2,061 loans to borrowers in Puerto Rico and the territories are left out. Only ZIP code, state, project county, gross approval and fiscal year are read (no borrower names, streets or lenders; the files have no race columns). |

**Decision (default, not scored):** SBA lending is context inside Finance & Capital: it measures use of a federal guarantee program, not the size of a financial centre. Points and weights are unchanged; the version moves 1.2 -> 1.3 because the files gain fields.

Published as atlas v280 (2026-12-12). Built by `regions/pillars/apply_stage_f.py` (in place, after `build_finance_units.py`; `make finance`), adding `s7_n`, `s7_amt`, `s7_sm`, `s5_n` and `s5_amt` to the Finance county, unit and subarea rows. Each loan goes to the borrower's ZIP code read as a 2020 ZCTA, shared to its tracts by ACS 2020-24 residents in the overlap (residents x shared land share), then to atlas units and subareas by their tracts; 440 loans whose ZIP is not a ZCTA go to the project county the file names, shared by residents. Counties are the sums of their units. The view adds three measures (SBA lending per resident, loans per 10,000 residents, share of 7(a) loans of $150,000 or less) and a "Small-business lending (SBA)" section in the area panel. Nationally 6.5 loans per 10,000 residents and $357 per resident over the three years; Los Angeles County 8.7 and $564.

## Stage G: momentum (2019 vs 2025)

Already in the plan: each pillar's points in 2019 and 2025 on the same units, where sources reach back (QCEW, BEA, ACS
2015–19). No new hosts.

### Stage G decision and build (2026-12-12)

**Owner decision: pillar job momentum, not 2019 points.** Rebuilding every pillar for 2019 would hold several components at 2025 (CMS stays, Form D, SEC adviser assets, PAD-US), so a points change would partly measure method. Instead each scored pillar shows the 2019-25 change in jobs and in pay per job in its own industries (BLS QCEW annual averages, county by industry, data.bls.gov CEW open data API; private unless noted):

| Pillar | Industries | Jobs 2019 -> 2025 | Pay per job |
|---|---|---|---|
| Manufacturing | 31-33 less 3254, 3391 | 12.19M -> 11.95M (-1.9%) | +28.0% |
| Energy & Resources | 11, 21, 2211, 324 | 2.44M -> 2.33M (-4.3%) | +24.6% |
| Professional Services | 54 less 5415, 541714 | 7.34M -> 8.39M (+14.2%) | +31.5% |
| Technology & Information | 51, 5415 | 5.01M -> 5.22M (+4.3%) | +52.4% |
| Finance & Capital | 52 | 5.98M -> 6.31M (+5.6%) | +35.9% |
| Health Care | 62, 3254, 3391, 541714 | 21.02M -> 23.93M (+13.9%) | +28.7% |
| Universities & Research | 6113 (all ownerships), 5417 less 541714 | 3.55M -> 3.80M (+6.8%) | +30.4% |
| Tourism | 71, 721 | 4.48M -> 4.58M (+2.2%) | +33.2% |
| Infrastructure | 48-49, 42 | 11.37M -> 12.66M (+11.4%) | +27.8% |
| Government & Defense | federal and state government (ownerships 1, 2) | 7.45M -> 7.69M (+3.2%) | +29.5% |
| Corporate Power | 55 | 2.40M -> 2.61M (+8.4%) | +31.5% |

Published as atlas v280 (2026-12-12). Talent has no industry definition and gets no momentum. Built by `regions/pillars/build_momentum.py` (`make momentum`), writing `regions/pillars/momentum_{counties,units}.json` (published as `data/pillars/momentum/`; fields `<pillar>_j19`, `_j25`, `_w19`, `_w25`, `_f19`, `_f25`, all additive). Withheld cells: BLS withholds many county cells, more in 2025 than in 2019 (information: 2.22M of 2.85M jobs published by county in 2025, and 21 states' rows withheld). A withheld state row takes its published counties plus a share of the national remainder by its withheld counties' establishments; a withheld county cell takes its state's remainder by establishments, in each year; subtracted cells that are filled (for example 5415 inside 54) are capped at the national ratio of the subtracted industries to the added ones. The filled jobs are kept (`_f19`, `_f25`), and the viewer shows no change where filled cells are more than half an area's jobs in either year or where it has fewer than 200 jobs. Connecticut's planning regions (and two Alaska areas created since 2019) take their state's 2019-25 change. Pieces of split counties share their county's values by 2025 QCEW jobs, so they show the county's rate; subareas share their piece's by LODES jobs. The view adds two measures to each scored pillar (job growth and pay growth in its industries) and a "Momentum 2019-25" section in the area panel; points are unchanged.

## Hosts to allow (exact names; batches of 20 at most)

`data.humdata.org`, `www.dol.gov`, `edopportunity.org`, `stacks.stanford.edu`, `evictionlab.org`, `wonder.cdc.gov`,
`data.hrsa.gov`, `svi.cdc.gov`, `data.cdc.gov`, `api.reporter.nih.gov`, `www.uscis.gov`, `opendoorsdata.org`,
`emp.lbl.gov`, `www.ffiec.gov`, `ffiec.cfpb.gov`, `data.sba.gov`. Already allowed in the build environments:
`www2.census.gov`, `www.ers.usda.gov`, `reporter.nih.gov`, `www.nsf.gov`, `data.cms.gov`, `www.transtats.bts.gov`,
`www.eia.gov`.
