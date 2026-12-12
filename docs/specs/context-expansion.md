# Context expansion: Climate & Hazards, Environment & Nature, Politics & Religion (2026-12-07)

Three context views (described, never scored) replace or join the current context set. Owner decisions, 2026-12-07:

| Decision | Choice |
|---|---|
| How election and religion data are treated | Like any other context indicator: maps, panels, the Metro Viewer's indicator list and its similarity sets. The race rule is not extended to them (race stays behind the Metro Viewer switch). They never enter pillar points, typologies, indices or the community grouping, as no context measure does. |
| Vote-share colours | Conventional diverging blue (Democratic) to red (Republican) through a neutral midpoint, checked for colour-blind contrast |
| Election detail below counties | Precinct results aggregated to county pieces and subareas |
| Environment & Nature scope | EPA tables (toxic releases, drinking-water violations, Superfund sites), PAD-US protected and public land, and NLCD land cover and tree canopy |

## Stage 1: split Climate & Environment (no new data)

- **Climate & Hazards** (ID `climate`, so existing links keep working): FEMA National Risk Index losses and resilience,
  disaster declarations, floodplain and flood insurance, NFIP claims, climate normals and recent warming.
- **Environment & Nature** (ID `environment`): air quality (AQI, unhealthy days), modelled PM2.5, large-facility
  emissions, renewable and carbon-free shares of generation; later stages add the new measures.
- Both read the same county and unit files (`data/pillars/climate/`), as Housing and People & Migration share theirs.
  Old links to the moved measures (`#climate…!m=aqi|usg|pm25|ghgpc|renw|cfree`) redirect to Environment & Nature.

## Stage 2: Environment & Nature additions (built 2026-12-07)

| Measure | Source | Placement |
|---|---|---|
| Toxic releases (lb, and per resident) | EPA Toxics Release Inventory, 2024 facility file | facility coordinates to tracts |
| Drinking-water health-based violations | EPA SDWIS: violations by public water system, systems by county served | county; pieces by population served (county share) |
| Superfund (NPL) sites | EPA SEMS / NPL list | site coordinates |
| Protected and public land (share of area; GAP 1–2 protected share) | USGS PAD-US 4.0 GAP status layer (fee and easement, overlaps counted once; proclamation boundaries and private filler left out) | rasterized at 120 m onto the NLCD grid in the lower 48 (GAP 1–2 drawn last); polygons intersected with tracts in Alaska and Hawaii |
| Land cover: tree canopy, forest, wetland, cropland and pasture, developed shares | Annual NLCD 2025 land cover and USFS tree canopy cover 2025 (v2025-6), read at 120 m (4×4 cells of 30 m) | raster cells to tracts (lower 48 only) |

Hosts: `data.epa.gov` (allowed), `www.sciencebase.gov` and its file store, `www.mrlc.gov` (and the Forest Service
clearinghouse `data.fs.usda.gov` for canopy). Python: `rasterio` (PyPI) for the rasters.

## Stage 3: Politics & Religion (new context view, ID `politics`; built 2026-12-07)

| Measure | Source | Placement |
|---|---|---|
| Presidential vote shares 2016, 2020, 2024; margin; swing 2020–24 | MIT Election Data + Science Lab county returns (Harvard Dataverse) | counties; pieces and subareas from precinct returns |
| Turnout (votes ÷ citizens of voting age) | the same, and Census CVAP special tabulation 2019–23 | counties, tracts |
| Precinct returns 2020 and 2024 | NYT precinct maps (GitHub) and VEST via the Election Lab where NYT has none | precinct polygons intersected with tracts, votes shared by area × population |
| Religious adherents by tradition (evangelical, mainline, Black Protestant, Catholic, Latter-day Saints, Orthodox, Jewish, Muslim, other); congregations per 10,000 | U.S. Religion Census 2020 (ASARB) county file | counties; pieces and subareas take their county's rates (marked county-level) |

Presentation: vote-share maps use the blue–red diverging scale; margins and swings are signed; turnout and religion
use sequential scales. The panel says plainly which figures are county-level for a piece. Hosts: `dataverse.harvard.edu`
and its file store (`dvn-cloud.s3.amazonaws.com`), `github.com`, `raw.githubusercontent.com`,
`media.githubusercontent.com`, `election.lab.ufl.edu`, `www.usreligioncensus.org` (or `www.thearda.com`).

## Stage 4: Politics and Religion as two views (2026-12-12; no new data)

- **Politics** (keeps the ID `politics`): presidential margins 2016, 2020 and 2024, swings, third-party share and turnout.
- **Religion** (new ID `religion`): adherents, the traditions' shares and congregations per 10,000 residents.
- Both read the same county and unit files (`data/pillars/politics/`), as Housing and People & Migration share theirs;
  nothing is rebuilt. Each area panel links to the same area in the other view.
- Old links to the moved measures (`#politics…!m=adh|evan|cath|mprt|bprt|lds|jew|mus|cngpc`) open Religion.
- The Metro Viewer keeps one Politics & Religion indicator group and one "Politics and religion" similarity set: its
  community-area peers are precomputed (`build_community_files.py`), and splitting the set needs that rebuild.

## Rules that do not change

Context views are not ranked and take no part in pillar points, typologies, the Composite or the metro profiles. Every
county, unit and subarea file adds up where its fields are counts. The race rule (race and ethnicity only behind the
Metro Viewer's switch) is unchanged.
