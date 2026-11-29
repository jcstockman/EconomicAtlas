# Atlas layers and the measure registry

Status: adopted 2026-11-29 (the layer organization proposed 2026-11-21). The pillar regroup proposed on the same date is under review and not yet adopted; see "Pillar regroup" below.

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

## Pillar regroup (proposed 2026-11-21; under review)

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

### Review findings (2026-11-29, awaiting decision)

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

## Interface (decided 2026-11-29)

The interface work goes into the Metro Economic Atlas, the product under adopted decision 1. The Economic Atlas Map's US, metro and county views, area profiles and 46 indicators become that atlas's geography layer and its Context and Outcomes data. The Economic Atlas Map then points to the atlas.
