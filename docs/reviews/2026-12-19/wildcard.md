# Wild-card review: task-based review with three user personas (v288, app44)

Method: I drove the built app (app44, identical to live v288) in headless Chromium at 1440×900 (one phone pass at 390×844) and tried to answer each question **only through the interface**: menus, dropdowns, the pillar search box, clicking map marks, rows and legends. Scripts live in `review5/wk/`. Screenshots are in `review5/wild_shots/`. Counts of clicks and interactions are approximate. "Time" assumes a first-time user who reads the panels.

Legend: **S** = success, **P** = partial, **F** = fail.

---

## Persona 1: regional economic-development officer, Columbus OH

| # | Question | Result | Path taken | Clicks / time | Where stuck, misled or missing |
|---|---|---|---|---|---|
| 1a | What are our strongest sectors? | **S** | Home → Metro Viewer → Metro area dropdown → Columbus → scroll the profile to "Pillar points" (`p1_02_pillars.png`) | 3 + scroll, ~1 min | Strengths show clearly: Corporate Power 1.77×, Health Care 1.38× and Universities & Research 1.36×. However, the rank column ranks **points** (size), so a 2.2M metro sits around 20th–40th in everything, and the user has to read the small grey "intensity" line to see specialisation. The "US 1,000" column has the same value in every row and carries no information. The Metro Viewer does not say what "intensity" is per. The Manufacturing pillar gives the same metro **0.78× (per job)** while the Metro Viewer says **0.89× US**. |
| 1b | …compared with peers? | **P** | Pillars → Manufacturing → type in "Find an area or county" → pick "Columbus, OH Metro Area" from the datalist → "Compare with another CBSA…" → pick Indianapolis (`p1_08_compare.png`) | ~8, 3–4 min | Typing "Columbus" and pressing Enter does nothing (silently). The user must pick the exact datalist entry. Only **two** metros can be compared at a time. The comparison opens with "Commuting between them" for metros 175 miles apart ("1,621 workers cross between them each day"), which is not credible for that distance, and the side-by-side table sits below it. The side-by-side table itself is very good: all 12 pillars with ranks, plus pay, growth and real income. No peer-group benchmark (for example "Columbus vs its 6 peers' median") exists anywhere. |
| 2 | Where are our job centres, and are they growing? | **P** | Metro Viewer → Columbus → Map detail → tick Employment districts and Highways → Level: Community areas → Shade by: Job momentum 2019–24 → hover the dots and squares (`p1_10_momentum_centres.png`, `p1_11_centre_tip.png`, `p1_12_emp_tip.png`) | ~8 + hovering each mark, 5 min | Centres and employment districts are well named and typed (Downtown Columbus 100k, Easton, Polaris, Rickenbacker 61k…). However, **no centre or district shows its own growth**: the tooltip gives jobs in 2024 only. The user has to judge growth from the colour of the community areas underneath. Centres can only be found by hovering small marks. There is no list or table of centres or districts and no way to search them. Momentum is "2019–24" here and "2019–25" in Economic Base, which looks like an inconsistency to a lay user. Separately, New Albany (Intel, data centres) and Honda Marysville do not appear as employment districts. A local reviewer should verify that. |
| 3 | Which neighbourhoods have low job access? | **F** (proxies only) | Metro Viewer → Community areas → Shade by: Jobs-housing role, then Households without a vehicle, then Mean travel time (`p1_13_jh.png`, `p1_14_novehicle.png`) | ~6, 4 min | The atlas has no job-accessibility measure (jobs reachable within 30/45 min by car or transit), even though it holds LODES origin–destination data. "Jobs-housing role" answers a different question (jobs ÷ resident workers in the same area). The measure column of the community table is **clipped** at the right edge: "Bala…", "Employment c…". It needs a horizontal scroll that is not visible (`.pl-tw` scrollWidth 460 vs 423). |
| 4 | Who are our closest peer metros? | **S** | Metro Viewer → Columbus → "Most similar metro areas" (Overall, Economy, People and housing…) | 3, <1 min | This works well: Kansas City, Oklahoma City, Indianapolis, Cincinnati, Lexington, each with "differs most in …", and every peer is clickable. **But** the "Overall" peers use population change, which is wrong for Columbus (see H1). Downtown Columbus's district peers are all explained as "differs most in population change", which is a symptom of the bug. |
| 5 | Is our population growing? (follow-up while reading the profile) | **F (wrong answer)** | Metro Viewer profile → "Population change, April 2020 to July 2025" | 0 | It shows **−2.4%, 103rd/113**. Two rows above, the same profile shows 2,138,926 → 2,242,028 (+4.8%). People & Migration shows **+4.8%** for the same metro. The district "Columbus: Downtown, East & South Sides" shows **−21.6%, 614th/617** (`p1_15_popchange_bug.png`). |

## Persona 2: journalist, housing and affordability (US-wide, then Atlanta)

| # | Question | Result | Path | Clicks / time | Issues |
|---|---|---|---|---|---|
| 1 | Where are rents most burdensome across metros? | **S** | Context → Housing → Colour by: Rent-burdened renters (`p2_01_housing_burden.png`) | 3, <1 min | It gives an instant ranked "Top CBSAs" list (Miami 64%, Port St. Lucie, Naples…) with the source (ACS 2020–24, B25070) underneath. This is excellent. It is missing a caveat that college towns (Gainesville, College Station, Boulder, Tallahassee) top the list because of student renters. A journalist could easily print that as a finding. There is no margin of error. |
| 2 | Within Atlanta, which neighbourhoods are most rent-burdened? | **S/P** | Metro Viewer → Atlanta → Community areas → Shade by: Renters paying 30%+ → click the column header to sort (`p2_02_atl_burden.png`) | ~6, 2 min | Sorting works and the profile breadcrumb locates an area well: Atlanta › Fulton & DeKalb › DeKalb County › Gresham Park & South DeKalb › Blue Creek Forest. The trouble is the names: the top areas are **generated names a local would not recognise** ("Blue Creek Forest", "Mountain Park: Corinth Hills (Southeast)", "Nicholasville (North)", "Irondale & Bonanza", "Jackson Township", "Dougherty (West)"). Values such as 82.4% for 16.6k residents come with **no MOE or reliability flag**. The legend reads "0.0% to 100.0%" (`p2_03_atl_area_profile.png`). |
| 3 | Which neighbourhoods changed most? | **P** | Shade by: Population change → sort; Neighbourhood type → click a type to filter (`p2_04`, `p2_07`, `p2_08`) | ~6, 3 min | Only population change and job momentum describe change. Home values, rents and incomes over time are not available below the county level, so the core housing story (where rents or prices rose) cannot be told for neighbourhoods. All five Sandy Springs areas show exactly **−3.0%** and all three Johns Creek areas **−2.6%**: city-wide estimates shared to every neighbourhood. They read as precise local values. The click-to-filter on Neighbourhood type works and is kept in the link (`&c=3`). |
| 4 | Can I cite the source and year? | **P** | Per-row source appears only as a hover `title` ("ACS 2020-2024 B25070, 2020-2024"); there is a long source paragraph at the foot of the profile; About → Sources by pillar | — | There is no visible source column, no "cite this view" text and no data date on the view (the build date appears only on Home and About). Hover tooltips do not exist on phones. |
| 5 | Can I share a link to exactly this view? | **S/P** | The URL hash follows metro, level, selection, shade and filter: `#metro-12060-community-community-12060-SD003-02!s=i%3Ashare_rent_burdened` reopens the same area and shade (tested) | 0 | There is no "copy link" or share button, and nothing tells the user the URL is shareable. Sort order and zoom are not kept. The doubled "community-community" in the link looks broken. There is **no download, CSV or print** anywhere, so a journalist cannot take the numbers out except by copying from the page. On a phone, a deep link opens scrolled to the profile, which is good (`p2_09_phone_atl.png`). |

## Persona 3: site-selection consultant, advanced manufacturing (Phoenix vs Columbus vs Greenville SC)

| # | Question | Result | Path | Clicks / time | Issues |
|---|---|---|---|---|---|
| 1 | Labour pool and pay | **P** | Manufacturing pillar → search → each metro (Phoenix 136k manufacturing jobs, electronics 2.5×; Greenville 13.0% of jobs, 1.61×); Talent → pay and bachelor's | ~15 over 3 metros, 8–10 min | There are no production, trades or technician occupation counts: "Skilled occupations" means management, STEM and health practitioners. There is no unemployment or labour-shed size in the pillar panel (it exists in Outcomes and in the Metro Viewer). Comparison is limited to two metros at a time. "Largest manufacturing industries" percentages use a different denominator from the headline (Phoenix: 28,931 jobs is shown as 19.5%, but it is 21.2% of the 136,145 headline). |
| 2 | Power and energy pipeline | **S/P** | Energy & Resources → Phoenix → Power pipeline (`p3_01_energy_phx.png`) | ~4 per metro | This is very good and unusual: 6.1 GW planned, 43% under construction, by technology, with EIA-860M dated October 2026, plus the largest plants. It does not include industrial electricity price, the utility or ISO (the "Power control regions" map exists but is not in the panel) or water supply, which is decisive in Phoenix. The wording "Planned retirements 3 MW operating, with a retirement date" is hard to read. |
| 3 | Infrastructure | **S/P** | Infrastructure pillar → Phoenix | ~4 per metro | Air passengers, cargo, freight tons, broadband and 5G are present. There is no distance to interstate, rail-served sites or intermodal terminal. "Logistics jobs 2025 90,762" sits next to "Jobs in transportation, warehousing and wholesale 207,647" in the same panel with no explanation of the different definitions. |
| 4 | Industrial employment districts | **P** | Metro Viewer → Phoenix → Map detail → Employment districts → legend "Manufacturing" filter (`p3_02`, `p3_03`) | ~7, 3 min | The filter works and the names are useful (Intel Ocotillo, Intel Chandler, Falcon Field & Boeing Mesa). However, the squares are tiny and coloured close to the district fill, so they are nearly invisible at metro zoom. One manufacturing district is hidden under the Downtown Phoenix CBD circle. There is no list, no land area in acres or square miles (km² only, unlike the rest of the atlas), no growth and no way to compare districts across metros. |
| 5 | Momentum | **S** | The pillar "Momentum 2019–25" box (Phoenix manufacturing jobs +9.3% vs US −1.9%) and the compare table (job growth and real GDP growth since 2019) | — | This works well. The labels differ by view ("Job momentum 2019–24", "2019–25", "Job growth since 2019"). |

**Task scorecard (15 questions):** 5 S, 2 S/P, 6 P, 2 F. One of the F answers is worse than a miss, because the app shows a wrong number with confidence.

---

## Findings, ranked

### High

**H1. Population change is wrong for county pieces, and the error spreads to 9 metros, 17 districts and 9 split counties, and into the peer matching.**
- **Evidence.**
  - Columbus metro profile: 2,138,926 → 2,242,028 (+4.8%), but "Population change" reads **−2.4%, 103rd/113**. The People & Migration pillar says +4.8%.
  - District 18140-D14 shows **−21.6%, 614th/617**. The legend range runs to −91.3% (`p1_15_popchange_bug.png`).
  - Across `data/places/indicators.json` (computed change vs pop2025/pop2020):
    - Metros: San Antonio 3.0% vs 10.0%, Springfield MO −11.3% vs +5.3%, Charleston SC −7.5% vs +11.2%, Des Moines, Kansas City, Minneapolis, Oklahoma City and Tulsa.
    - Counties: Dallas IA −40.6%, Wright MN −44%, Fairfield OH −46.6% and others.
    - Units: 22 pieces, for example 19049-02 −75%.
- **Cause.** In `regions/atlas/build_indicators.py:316–321`, the April 2020 estimates base for pieces is summed only from `tract_pop2025.csv` (the originally split counties). A piece of a newly split county is not in `tbase`, so it falls back to the **whole county's** estimates base. Sub-districts and community areas use `tract_pop2025_metro.csv` and are correct.
- **Impact.** This is the first growth number an economic-development officer looks for. It is also part of the "Overall" similarity vector, so peers and their "differs most in …" explanations are distorted.
- **Fix.**
  - Build `tbase` from `tract_pop2025_metro.csv` as well, or fail loudly when a piece is missing.
  - Add a build check that |change − (pop2025/base − 1)| stays small and that the metro and People pillar values agree.

**H2. Metros, centres and neighbourhoods cannot be compared as sets.**
- **Evidence.** Every question about peers needs one-by-one flipping. The pillar comparison is limited to 2 areas. Centres and districts can only be read by hovering, one at a time.
- **Impact.** Persona 1 Q1b and all of Persona 3 took 3–10 minutes each and still ended without a single table.
- **Fix.** Add a "Compare up to 5 metros" table:
  - pillar intensity and points, growth, pay, housing cost and the energy pipeline, side by side;
  - seeded from the "Most similar metro areas" list ("compare with these peers");
  - showing each metro's rank within the peer set.

**H3. There is no search for places below the metro level, and the search box needs exact datalist matches.**
- **Evidence.**
  - The Metro Viewer has only the 113-item metro dropdown. A user cannot type "Midtown", "Gahanna" or "Blue Creek Forest".
  - The pillar search ignores "Columbus" + Enter; only the exact datalist string "Columbus, OH Metro Area" works.
  - The global "Find a metro or company" input `#q` exists but is never visible on any view (Home, Corporate Power, Metro Viewer, Housing, Regions).
- **Fix.** Add one fuzzy search across metros, districts, sub-districts, community areas, centres and employment districts that jumps to the Metro Viewer. Accept partial matches and Enter on the first hit.

### Medium

**M1. Generated community-area names mislead local readers.** Atlanta's top rent-burden areas include "Nicholasville (North)", "Dougherty (West)", "Irondale & Bonanza", "Jackson Township" and "Blue Creek Forest". These read like places in other states or invented places, and the ID prefix differs from the parent (12060-SD003-02's parent is SD043). For a journalist this is the biggest barrier to quoting a neighbourhood figure. Fix: show a plain "near <well-known place>, <county>" descriptor on every generated name, and badge generated names as generated.

**M2. Local estimates look precise when they are not.**
- No MOE or CV is shown for ACS community-area values (for example 82.4% rent burden for 16.6k residents).
- City-wide population estimates are repeated identically in every neighbourhood of a city (Sandy Springs −3.0% ×5, Johns Creek −2.6% ×3).
- The dotted/dashed "tier" underline is too subtle.

Fix: grey or hatch values with CV over 30%, and add an "estimated from the city total" note when sibling areas share one value.

**M3. The legend panel covers the map.** At 1440×900 the bottom-left legend (about 360×600 px when a typology or map detail is on) hides about a quarter to a third of Columbus and Atlanta. The map is centred in the full frame, not in the free space (`p1_10`, `p1_13`, `p2_08`). Fix: make the legend collapsible, collapsed by default when it is taller than about 250 px, or fit the map to the uncovered area.

**M4. The community table clips the measure column.** The last column is cut ("Bala…", "De", "Employment c…"), and the horizontal scroll inside `.pl-tw` is invisible. Fix: wrap or shorten the column, or drop the ID line to free width.

**M5. Job centres and employment districts have no growth, list or export.** The tooltip shows only 2024 jobs. Fix: add 2019→2024 LODES change to each centre and district, and add a sortable "Job centres" tab under the metro table.

**M6. There is no job-access measure.** LODES origin–destination data and commute times are already in the atlas. Fix: add "jobs reachable within 30 min (car) / 45 min (transit)", or at least "jobs within 10 miles", at community level.

**M7. The two-metro comparison opens with long-distance commuting.** It treats LODES "main job" addresses between Columbus and Indianapolis (175 miles) as daily crossings. Fix: show the side-by-side table first, and hide or caveat flows when the metros are more than about 100 miles apart ("remote or administrative addresses, not daily commutes").

**M8. There is no data download or citation helper.** No CSV, no "copy link" and no "cite this" block. Fix: add a "Copy link" button that also copies a citation line (indicator, source table, years, atlas build date) and a CSV export of the current table.

### Low

- **L1.** The Metro Viewer pillar table: the "US 1,000" column is constant, the rank is by points rather than intensity, and intensity has no denominator. It disagrees with the pillar panel (0.89× vs 0.78×). Label it "intensity per resident" (or whatever it is) and consider ranking by intensity.
- **L2.** Period labels are inconsistent: "Job momentum 2019–24" (Metro Viewer), "2019–25" (Base), "Job growth since 2019" (compare). US population change is +2.8% (Metro Viewer) vs +3.1% (People). US median household income is $81,202 vs $80,734.
- **L3.** The ranked rent-burden list has no college-town caveat.
- **L4.** Employment district land is in km²; the rest of the atlas uses square miles.
- **L5.** "Largest manufacturing industries" shares use a denominator that differs from the headline jobs.
- **L6.** The Metro Viewer header paragraph (about 100 px of release jargon: "geography release 3.3", "82 Context and Outcomes indicators") pushes the map below the fold on laptops.
- **L7.** The legend range for sevenths reads "0.0% to 100.0%" or "−91.3% to +44.0%". Show the class breaks instead.
- **L8.** "Columbus OH official" under community names reads as jargon; it means the name comes from the city's official neighbourhoods.
- **L9.** Data question for the data reviewers: Indianapolis scores Universities & Research 2.33 (#101 of 925), which is very low for IU School of Medicine and IUPUI. This is probably HERD reported at the Bloomington campus.
- **L10.** Infrastructure panel: "Logistics jobs 90,762" sits next to "transportation, warehousing and wholesale 207,647" with no explanation of the different definitions.

---

## What the atlas does uniquely well
- **Depth and consistency of geography.** Metro → sub-metro → district → sub-district → neighbourhood with one indicator set and breadcrumbs. No public tool lets you go from "Columbus vs peers" to a 15k-person neighbourhood in three clicks.
- **Typologies that tell a story**: business centres typed by function, named employment districts (Intel Ocotillo, Rickenbacker Logistics), neighbourhood types, jobs-housing role and job momentum. Click-to-filter is kept in the link.
- **Explainable peers.** "Most similar metro areas … differs most in X", by facet, is a genuinely useful and novel feature.
- **Panels a specialist can trust.** Sources, years and methods are stated next to the numbers. The energy pipeline (EIA-860M, October 2026, by status and technology) and the momentum boxes are better than most commercial site-selection dashboards.
- **Links that reopen the exact view**, including the selected area, shade and filter.

## Biggest barrier to real use
**Getting a comparable answer out.** Every persona's questions are "X vs Y vs Z" or "list the top N". The app answers well for one place at a time. It has no multi-area comparison, no lists for centres or districts, no search below the metro level and no export. Even successful tasks cost 3–10 minutes of flipping and transcribing. The one place where the app gives a confident headline number to an economic-development user (population change) is **wrong for nine metros**, so trust breaks at the first question.

## Top 5 recommendations
1. **Fix the population-change error for pieces (H1)** and add a cross-view consistency test: Metro Viewer vs People & Migration, and computed vs stored change. Rebuild the similarity peers afterwards.
2. **Add a multi-metro comparison table (up to 5)** reachable from the profile's "Most similar metro areas" list, with pillar intensities, growth, pay, housing cost and the energy pipeline, plus a CSV download.
3. **Add a single fuzzy search** for metros, neighbourhoods, centres and employment districts, and make the pillar search accept partial text and Enter.
4. **Make neighbourhood numbers quotable**:
   - a plain locator for generated names;
   - MOE or reliability shading for ACS values;
   - a flag on values shared from a city total;
   - a visible source and year per indicator, not only on hover;
   - a "Copy link + citation" button.
5. **Turn job centres and employment districts into data, not just map marks**: add a sortable list per metro with 2019–24 job change, type and size, larger and more visible markers, and a job-access measure for neighbourhoods built from the LODES data the atlas already holds.
