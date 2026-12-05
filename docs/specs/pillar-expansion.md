# Pillar expansion: 12 pillars, 6 context views, 3 outcomes views

Status: plan agreed 2026-12-05; all seven stages built 2026-12-05 (atlas v239–v246). Each stage was published, checked and committed on its own.

| Stage | Status |
|---|---|
| 1. Split Industrial & Energy | done 2026-12-05 (atlas v239; `layers.md`, "Pillar expansion, stage 1") |
| 2. Professional Services | done 2026-12-05 (atlas v240; `layers.md`, "Pillar expansion, stage 2") |
| 3. Technology & Information; Innovation & Venture dissolved | done 2026-12-05 (atlas v241; `layers.md`, "Pillar expansion, stage 3") |
| 4. Housing and People & Migration | done 2026-12-05 (atlas v243; `layers.md`, "Pillar expansion, stage 4") |
| 5. Mobility & Land Use | done 2026-12-05 (atlas v244; `layers.md`, "Pillar expansion, stage 5") |
| 6. Public Finance | done 2026-12-05 (atlas v245; `layers.md`, "Pillar expansion, stage 6") |
| 7. Outcomes in three views | done 2026-12-05 (atlas v246; `layers.md`, "Pillar expansion, stage 7") |

## Target

| | Today (atlas v238) | Target |
|---|---|---|
| Scored pillars | 10 | 12 |
| Context views | 3 | 6 |
| Outcomes views | 1 (Outcomes & Opportunity) | 3 |

**Pillars (12):** Corporate Power, Talent, Universities & Research, Infrastructure & Logistics, Tourism, Culture &
Recreation, **Manufacturing**, **Energy & Resources**, Government & Defense, Finance & Capital, Health Care,
**Professional Services**, **Technology & Information**. Industrial & Energy splits in two, and Innovation & Venture is
dissolved into other pillars.

**Context views (6):** Economic Base, **Housing**, **People & Migration**, Climate & Environment, **Mobility & Land Use**,
**Public Finance**. Housing & Demographics splits in two.

**Outcomes views (3):** **Prosperity**, **Opportunity**, **Health & Resilience**.

## Rules that do not change

- Every scored pillar shares 1,000 points among counties and adds up through atlas units, districts, sub-metros, metro
  areas and the OMB areas. Context and outcomes views are described, not scored.
- No double counting: a job, a dollar or a patent counts in one pillar only. The overlaps to respect are listed under
  each stage.
- Race and ethnicity are not used in any pillar, typology, index or score.
- View IDs and links keep working: a renamed view keeps its ID, and a retired view's links open its successor.

## Composite

- **Default weights: equal** (every pillar 1), decided 2026-12-05. They replace the tiered defaults (Corporate Power 2;
  Talent, Innovation, Infrastructure, Industrial and Finance 1.5; the rest 1). Users still set their own weights, and
  links keep them.
- Composite results shift at each pillar stage; that is expected. The metro profiles (clusters on the pillars'
  intensities) are rebuilt at each pillar stage.
- Old links with ten weights (`!w=...`) are read in the old pillar order; pillars they do not name take weight 1.

## Stages

### 1. Split Industrial & Energy

- **Manufacturing** (keeps the ID `industrial`, so its links open Manufacturing): manufacturing jobs and manufacturing
  output, half each (22.5 + 22.5 of the old 100). As today, pharmaceuticals and medical devices (3254, 3391) stay Health
  Care's, and refining is out of output.
- **Energy & Resources** (new ID `energy`): agriculture (farm receipts), extraction (mining, quarrying, oil and gas
  GDP), power generation (net MWh), refining capacity and the clean-energy build-out, in their old proportions
  (12.5 : 12.5 : 12.5 : 7.5 : 10, rescaled to 100).
- Both rebuilt from the same sources and atlas-unit placements; nothing new is fetched.
- **Built 2026-12-05.** Manufacturing is typed by its industry mix (eight groups of 3-digit industries); Energy & Resources
  keeps the component groups and takes the power plant control flows and regions. The Composite has eleven pillars with
  equal weights; the metro profiles were re-clustered, and the energy-led profile is renamed Energy, resource and port
  centers (its centre: Energy & Resources 2.2×, Manufacturing 1.0×).

### 2. Professional Services (new, ID `professional`)

- What it measures: services sold to firms elsewhere, such as law, accounting, consulting, architecture and engineering,
  design, advertising, and scientific and technical services.
- Candidate components, to be fixed at the start of the stage:
  - jobs in NAICS 54, less 5415 (Technology & Information's) and 541714 (Health Care's), above the level expected for
    the county's population (as Health Care's regional jobs);
  - the payroll of those jobs;
  - a measure of large firms' offices, if a usable public source exists.
- Overlaps: management of companies (NAICS 55) stays out; headquarters are Corporate Power's. Talent counts residents'
  degrees and occupations, not jobs by industry.
- **Built 2026-12-05.** Components fixed as regional professional jobs 50 and their pay 50 (jobs above the expected rate ×
  the area's average professional pay); no usable public source on large firms' offices was found, so that candidate was
  dropped. Typed by industry mix (seven groups of the eight 4-digit industries).

### 3. Technology & Information (new, ID `tech`); Innovation & Venture dissolved

- Technology & Information, candidate components:
  - jobs in software publishing (5132), telecommunications (517), data processing and hosting (518), web search and
    other information services (519), and computer systems design (5415);
  - their payroll;
  - invention in computing, electronics and telecommunications (see below).
- Overlaps: film, broadcasting and publishing (512, 516, 5131) stay Tourism's (creative industries); broadband stays
  Infrastructure's.
- **Innovation & Venture's parts move:**
  - **Invention (patents), split by technology** (decided 2026-12-05): each patent's fractional inventor credit goes to
    the pillar its technology class belongs to (PatentsView CPC classes): computing, electronics and telecommunications
    to Technology & Information; drugs, biotechnology and medical devices to Health Care; machinery, materials and
    other manufactured goods to Manufacturing; energy technologies to Energy & Resources. The class map is written
    down and checked at the start of the stage.
  - **Formation** (high-propensity business applications) to Talent, beside its dynamism component.
  - **Risk capital** (Form D) to Finance & Capital.
  - The co-invention flows follow invention.
- `innovation` links then open Technology & Information.
- **Built 2026-12-05.** Technology & Information: tech jobs, tech pay and technology invention, a third each. The class
  map is `regions/pillars/cpc_pillars.py` (technology 46.5% of patents, Manufacturing 32.0%, Health Care 16.2%, Energy &
  Resources 5.2%). Invention weights in the receiving pillars: Health Care 10%, Manufacturing 15%, Energy & Resources 10%;
  formation 20% of Talent; risk capital (Form D and SBIR/STTR together, as in Innovation & Venture) 15% of Finance. The
  metro profiles moved to k = 8 (Tech and knowledge hubs split from Command centers).

### 4. Split Housing & Demographics

- **Housing** (keeps the ID `housing`): cost, rents, prices, supply, permits and mortgage lending.
- **People & Migration** (new ID `people`): age, growth and its components, foreign-born residents and the migration
  flows. The county typologies (settlement type, USDA county types) move here from Outcomes.
- **Built 2026-12-05** as two views over the same data files. Median household income stays in Housing (for
  affordability); poverty is Outcomes'. The population-share types move to People & Migration with the migration sheds.

### 5. Mobility & Land Use (new context view, ID `mobility`)

- Commuting (mode, time, working from home), households without a vehicle, transit use, density and settlement
  patterns, and commuting flows (LODES). Mostly data the atlas already has, gathered in one place. Transit stays scored
  in Infrastructure; here it is described.

### 6. Public Finance (new context view, ID `fiscal`)

- Local government revenue, taxes (property tax among them), spending by function and debt per resident, from the
  Census of Governments 2022 (finance), with each county area's governments summed. The way a county's figures are
  shared among its pieces is decided at the start of the stage.
- **Built 2026-12-05.** Pieces and subareas: cities, towns and townships, and school districts matched to their Census
  boundaries by their 2020 block residents; county governments and special districts by residents. Municipalities in
  several counties are shared by their residents in each county part.

### 7. Outcomes in three views

- **Prosperity** (keeps the ID `indices`, so old links open it): real median household income, real income per
  resident, poverty and child poverty, income inequality, transfer share, rent burden, pay ÷ rent.
- **Opportunity** (new ID `opportunity`): prime-age employment, labour-force participation and unemployment,
  bachelor's degrees, upward mobility, talent attraction.
- **Health & Resilience** (new ID `wellbeing`): life expectancy, CDC PLACES adult health, health insurance, and the
  resilience, growth-pattern and concentration-risk indices.
- **Built 2026-12-05** as three views over the Outcomes data files. Real average pay goes with Prosperity (beside pay ÷
  rent); population and the megaregions stay with Prosperity; net domestic migration goes with Opportunity, beside the
  talent attraction index it feeds. The bar's Outcomes entry is a menu.

## Each stage

1. Build the data (counties, atlas units, subareas) and check that every pillar still adds to 1,000 and every piece and
   subarea to its parent.
2. Viewer: navigation, registry, measure lists, Composite and its profiles, the Metro Viewer's pillar points, About.
3. Tests: the route regression (new routes added), the Metro Viewer suites, phone layout.
4. Publish, update the specs (`layers.md` and this file), commit and push.
