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

`regions/atlas/measures.yaml` (version 1) holds the 46 indicators of `docs/specs/atlas-indicators.md`:
- **Context/Base:** 20 (QCEW jobs, wages, establishments and industry shares; BEA GDP and personal income).
- **Context/Housing:** 17 (population, age, origin, households, housing, commuting).
- **Outcomes & Opportunity:** 9:
  - median household income;
  - poverty, bachelor's degree, labour force participation, unemployment, uninsured and rent burden;
  - per capita income;
  - transfer share of income.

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
| Function | Industrial & Energy | manufacturing jobs and output (less pharma and medical devices, 3254/3391, kept in Health Care); agriculture; extraction; refining; one power measure (EIA-923 net generation); clean-energy build-out (under construction or in service since 2021, ≤10%). Manufacturing stays ≥45%. |
| Function | Government & Defense | federal civilian; military; state government (QCEW ownership 2, less 6112/6113 and 622); federal contracts (less SBIR/STTR actions, and less lab operator contracts unless labs stay here); federal labs (FFRDC), unless their operator contracts are counted under contracts |
| Function | Health Care | rebuilt around regional service: health jobs above the size-class median; non-resident Medicare stays (CMS); physicians; life sciences (3254/3391) |
| Capacity | Talent | bachelor's+ adults (ACS); skilled occupations, all six OEWS groups (11, 13, 15, 17, 19, 29); dynamism (QWI young-firm hires). Headline: the size-adjusted measure. |
| Capacity | Universities & Research | HERD; federal R&D grants to non-university nonprofits (NIH counted once here); higher-education jobs (IPEDS, QCEW 6112/6113) |
| Capacity | Innovation & Venture | invention (patents); risk capital (Form D, SBIR); formation (BFS). Tech workforce leaves for Talent. |
| Capacity | Infrastructure | air passengers, air cargo, ports, freight (FAF, with a key of NAICS 42 and 48–49 only), logistics workforce, transit, broadband at its v1 weight (7.5%) |
| Outcomes | Outcomes & Opportunity | rates and medians (poverty, median income, real income, prime-age employment, mobility, life expectancy) with the Cross-Pillar Indices |

**Each pillar still needs:** Structure and Flows measures for Talent and Universities & Research, which v1 lacks. Health Care's components are re-weighted when it is rebuilt.

## Interface (decided 2026-11-29)

The interface work goes into the Metro Economic Atlas, the product under adopted decision 1. The Economic Atlas Map's US, metro and county views, area profiles and 46 indicators become that atlas's geography layer and its Context and Outcomes data. The Economic Atlas Map then points to the atlas.

**Done 2026-11-29.** The atlas has a **Places** entry, first in its bar (`#places`, `#places-m<CBSA>`, `#places-c<county FIPS>`, `#places-u<state or US>`). It holds:
- **Views:** metro areas (districts and subregions), county pieces (with subareas) and the United States (all 3,315 atlas units), as in the Economic Atlas Map. The map fills the atlas's map area; the side panel holds the area table and the profile.
- **Indicators:** all 46. The indicator menu and the profiles are grouped by layer: Context: Housing, Context: Base, and Outcomes & Opportunity. Colours are the national classes.
- **Tiers:** each profile value shows its tier from `measures.yaml`. Derived values are underlined dotted and estimated ones dashed. County units take the county tier, pieces the piece tier, and areas of several units the least certain tier among their members, at least derived (`with_pieces` in `indicators.json`).

Sources are in `atlas_app/`: the shell, the Places module and the registry. The data is built by `make places OUT=DIR` (`regions/atlas/build_atlas_places.py`), which takes the indicator and US files as built and the metro and pieces shapes rounded to 0.0001°, 9.9 MB in all. The Economic Atlas Map now opens with a link to the same place in the atlas, and stays as a reference copy.

Next: the pillars are rebuilt one at a time on atlas units (adopted pillar map) and join Places' profiles under Functions and Capacities.
