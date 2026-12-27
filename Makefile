# Atlas build chain (docs/specs/*.md). Every step reads and writes files in regions/; inputs are fetched into CACHE once,
# logged and pinned by SHA-256 (regions/pieces/inputs/manifest.csv), so a rebuild from the same inputs is identical.
#
#   make all CACHE=/path/to/cache          the whole chain after a geography or data change
#   make pieces | release VERSION=1.4      county pieces, then freeze a numbered release
#   make data                              QCEW and BEA by atlas unit (BEA picks its latest year; BEA_YEAR=2025 pins it)
#   make atlas MAPSHAPER=/path/to/mapshaper    indicators, checks and the map's US shapes
#   make places OUT=/path/to/atlas/data/places  the Metro Viewer's data, to republish
#   make geo PILLARS=.../data/pillars OUT=.../data/geo   the atlas geography shared by every pillar
#   make app OUT=/path/to/app                the whole published atlas assembled from the repo (atlas_app/build_app.py),
#                                            with app_manifest.json; then make check-app and make test on the same OUT
#   make base PILLARS=.../data/pillars    Economic Base rebuilt on atlas units (regions/pillars/base_units.json)
#   make housing PILLARS=.../data/pillars Housing rebuilt on atlas units (regions/pillars/housing_units.json)
#   make climate PILLARS=.../data/pillars Climate rebuilt on atlas units (regions/pillars/climate_units.json)
#   make environment PILLARS=.../data/pillars RAW=...  Environment & Nature on counties and atlas units (regions/pillars/environment_{counties,units}.json)
#   make global                    Global connections on counties and atlas units (regions/pillars/global_{counties,units}.json)
#   make politics PILLARS=.../data/pillars RAW=...  Politics & Religion on counties and atlas units (regions/pillars/politics_{counties,units}.json)
#   make cpi PILLARS=.../data/pillars     Corporate Power rebuilt on atlas units (regions/pillars/cpi_units.json, cpi_counties.json)
#   make finance PILLARS=.../data/pillars GEO=.../data/geo   Finance rebuilt on atlas units (regions/pillars/finance_units.json)
#   make tourism PILLARS=.../data/pillars GEO=.../data/geo   Tourism rebuilt on atlas units (regions/pillars/tourism_units.json)
#   make industrial PILLARS=.../data/pillars GEO=.../data/geo   Industrial rebuilt on atlas units (regions/pillars/industrial_units.json)
#   make public PILLARS=.../data/pillars GEO=.../data/geo       Public Sector rebuilt on atlas units (regions/pillars/public_units.json)
#   make health PILLARS=.../data/pillars GEO=.../data/geo       Health rebuilt on atlas units (regions/pillars/health_units.json)
#   make labor PILLARS=.../data/pillars GEO=.../data/geo        Labor rebuilt on atlas units (regions/pillars/labor_units.json)
#   make innovation PILLARS=.../data/pillars GEO=.../data/geo   Innovation rebuilt on atlas units (regions/pillars/innovation_units.json)
#   make outcomes PILLARS=.../data/pillars   Outcomes & Opportunity on counties and atlas units, after make atlas (regions/pillars/outcomes_*.json)
#
# A source that changed upstream (a new BEA or Census release) stops the build at its pin: rerun with PIECES_REFRESH=1
# to accept it, then `make inputs` to re-pin. Grouping counties is slow and separate: `make groups FIPS="04013"`.

CACHE ?= $(error set CACHE=/path/to/a/cache/directory)
PY := python3
R := regions
VERSION ?= $(shell cat $(R)/pieces/VERSION)
MAPSHAPER ?= mapshaper
FIPS ?=

.PHONY: all groups estimates pieces release units keys data validate metros typologies atlas types shapes places lists geo base housing climate environment politics global momentum cpi finance tourism industrial public health labor innovation infrastructure research regroup professional tech mobility fiscal outcomes inputs check app check-app test

all: estimates pieces units typologies keys data metros atlas types inputs

estimates:                       ## tract 2025 estimates (sub-county method)
	cd $(R)/pieces && $(PY) build_tract_estimates.py --cache $(CACHE)

groups:                          ## regroup counties into pieces (slow; FIPS="..." for some counties)
	cd $(R)/pieces && $(PY) build_groups.py --cache $(CACHE) $(if $(FIPS),--fips $(FIPS))

pieces:                          ## crosswalk, demographics, shapes, subareas, checks
	cd $(R)/pieces && $(PY) build_crosswalk.py --cache $(CACHE) && $(PY) build_demographics.py --cache $(CACHE) \
	  && $(PY) build_geojson.py --cache $(CACHE) && $(PY) build_subareas.py --cache $(CACHE) && $(PY) check_pieces.py --cache $(CACHE)

release:                         ## freeze pieces release $(VERSION) (runs the checks first)
	cd $(R)/pieces && $(PY) release.py --cache $(CACHE) --version $(VERSION)

units:                           ## atlas units and the 2010 tract mapping
	$(PY) $(R)/units/build_units.py --cache $(CACHE) && $(PY) $(R)/units/build_tract2010.py --cache $(CACHE)

keys:                            ## allocation keys for split counties, and the same keys for subareas and community areas
	$(PY) $(R)/keys/build_keys.py --cache $(CACHE) && $(PY) $(R)/keys/build_subarea_keys.py --cache $(CACHE) && $(PY) $(R)/keys/build_community_keys.py --cache $(CACHE)

data:                            ## QCEW and BEA by atlas unit
	$(PY) $(R)/data/apply_qcew.py --cache $(CACHE) && $(PY) $(R)/data/apply_bea.py --cache $(CACHE)

validate:                        ## metro-as-county validation of the keys (independent of the pieces)
	$(PY) $(R)/keys/validate_keys.py --cache $(CACHE)

metros:                          ## districts and subregions, and their checks
	cd $(R)/metros && $(PY) build_metros.py --cache $(CACHE) && $(PY) check_metros.py --cache $(CACHE)

typologies:                      ## payroll addresses, business centres, employment districts and their checks (regions/typologies; before keys); the search index
	$(PY) $(R)/typologies/build_typologies.py --cache $(CACHE) && $(PY) $(R)/typologies/check_typologies.py --cache $(CACHE) \
	  && $(PY) $(R)/atlas/build_map_layers.py --cache $(CACHE) --typologies-only \
	  && $(PY) $(R)/atlas/build_search_index.py

types:                           ## typologies release B (after make atlas): jobs-housing, neighbourhood types, local and metro momentum, data/places/types.json
	$(PY) $(R)/typologies/jobs_housing.py --cache $(CACHE) && $(PY) $(R)/typologies/neighbourhood_types.py --cache $(CACHE) \
	  && $(PY) $(R)/typologies/local_momentum.py --cache $(CACHE) && $(PY) $(R)/typologies/momentum_types.py --cache $(CACHE) \
	  && $(PY) $(R)/typologies/build_types_json.py && $(PY) $(R)/typologies/build_makeup_json.py && $(PY) $(R)/typologies/check_typologies.py --cache $(CACHE) --types

atlas: shapes                    ## indicator tables (measures.yaml) and their checks
	$(PY) $(R)/metros/build_csas.py --cache $(CACHE)
	cd $(R)/atlas && $(PY) build_indicators.py --cache $(CACHE) && $(PY) check_indicators.py --cache $(CACHE)

shapes:                          ## light US shapes for the map (needs mapshaper: npm install mapshaper@0.6.102)
	cd $(R)/atlas && $(PY) build_us_shapes.py --mapshaper $(MAPSHAPER)

places:                          ## the Metro Economic Atlas's Places data (atlas_app/README.md): make places OUT=DIR
	cd $(R)/atlas && $(PY) build_atlas_places.py --out $(abspath $(OUT))

base:                            ## Economic Base on atlas units: make base PILLARS=<atlas data/pillars> (QCEW 2019, 2025; BEA 2019, 2024, latest)
	$(PY) $(R)/data/apply_qcew.py --cache $(CACHE) --year 2019 && $(PY) $(R)/data/apply_qcew.py --cache $(CACHE) --year 2025 \
	  && $(PY) $(R)/data/apply_bea.py --cache $(CACHE) --year 2019 && $(PY) $(R)/data/apply_bea.py --cache $(CACHE) --year 2024 \
	  && $(PY) $(R)/data/apply_bea.py --cache $(CACHE) && $(PY) $(R)/pillars/build_base_counties.py --cache $(CACHE) \
	  && $(PY) $(R)/pillars/build_base_units.py --pillars $(abspath $(PILLARS))

housing:                         ## Housing on atlas units: make housing PILLARS=<atlas data/pillars> (ACS tracts, FHFA ZIP5 index)
	$(PY) $(R)/pillars/build_housing_units.py --cache $(CACHE) --pillars $(abspath $(PILLARS))

climate:                         ## Climate on atlas units: make climate PILLARS=<atlas data/pillars> (NRI tracts, nClimGrid, GHGRP, EIA plants)
	$(PY) $(R)/pillars/build_climate_units.py --cache $(CACHE) --pillars $(abspath $(PILLARS))

environment:                     ## Environment & Nature on counties and atlas units (after make climate): make environment PILLARS=<atlas data/pillars> RAW=<dir with nlcd_lc_2025.zip, tcc_2025.zip, padus_gap.zip>
	$(PY) $(R)/pillars/build_environment.py --cache $(CACHE) --pillars $(abspath $(PILLARS)) $(if $(RAW),--raw $(abspath $(RAW)),--skip-rasters)

politics:                        ## Politics & Religion on counties and atlas units: make politics PILLARS=<atlas data/pillars> RAW=<dir with vest16/, vest20/, cvap2024.zip, tm_2024.csv, nyt2024.*, rcms2020.xlsx>
	$(PY) $(R)/pillars/build_politics.py --cache $(CACHE) --pillars $(abspath $(PILLARS)) --raw $(abspath $(RAW))

momentum:                        ## pillar job momentum 2019-25 (regions/pillars/momentum_{counties,units}.json): BLS QCEW county by industry
	$(PY) $(R)/pillars/build_momentum.py --cache $(CACHE)

global:                          ## Global connections on counties and atlas units (regions/pillars/global_{counties,units}.json): BTS T-100 airports, IPEDS students
	$(PY) $(R)/pillars/build_global.py --cache $(CACHE)

cpi:                             ## Corporate Power on atlas units: make cpi PILLARS=<atlas data/pillars> (ledger sites, Gazetteer places, LODES blocks)
	$(PY) $(R)/pillars/build_cpi_units.py --cache $(CACHE) --pillars $(abspath $(PILLARS))

finance:                         ## Finance on atlas units: make finance PILLARS=<atlas data/pillars> GEO=<atlas data/geo> (FDIC, NCUA, SEC IAPD, LODES)
	$(PY) $(R)/pillars/build_finance_units.py --cache $(CACHE) --pillars $(abspath $(PILLARS)) $(if $(GEO),--geo $(abspath $(GEO)))
	$(PY) $(R)/pillars/apply_stage_f.py --cache $(CACHE)

tourism:                         ## Tourism on atlas units: make tourism PILLARS=<atlas data/pillars> GEO=<atlas data/geo> (NPS, IRS BMF, ACS, venues)
	$(PY) $(R)/pillars/fix_tourism_counties.py --pillars $(abspath $(PILLARS))
	$(PY) $(R)/pillars/build_tourism_units.py --cache $(CACHE) --pillars $(abspath $(PILLARS)) $(if $(GEO),--geo $(abspath $(GEO)))

industrial:                      ## Industrial on atlas units: make industrial PILLARS=<atlas data/pillars> GEO=<atlas data/geo> (EIA-860/923, refineries)
	$(PY) $(R)/pillars/build_industrial_units.py --cache $(CACHE) --pillars $(abspath $(PILLARS)) $(if $(GEO),--geo $(abspath $(GEO)))

public:                          ## Public Sector on atlas units: make public PILLARS=<atlas data/pillars> GEO=<atlas data/geo> (USAspending, ACS, labs)
	$(PY) $(R)/pillars/build_public_units.py --cache $(CACHE) --pillars $(abspath $(PILLARS)) $(if $(GEO),--geo $(abspath $(GEO)))

health:                          ## Health on atlas units: make health PILLARS=<atlas data/pillars> GEO=<atlas data/geo> (CMS POS and clinicians, USAspending NIH)
	$(PY) $(R)/pillars/build_health_units.py --cache $(CACHE) --pillars $(abspath $(PILLARS)) $(if $(GEO),--geo $(abspath $(GEO)))

labor:                           ## Labor on atlas units: make labor PILLARS=<atlas data/pillars> GEO=<atlas data/geo> (LODES earnings and firm age, IPEDS)
	$(PY) $(R)/pillars/build_labor_units.py --cache $(CACHE) --pillars $(abspath $(PILLARS)) $(if $(GEO),--geo $(abspath $(GEO)))

innovation:                      ## Innovation on atlas units: make innovation PILLARS=<atlas data/pillars> GEO=<atlas data/geo> (PatentsView: USPTO key)
	$(PY) $(R)/pillars/build_innovation_units.py --cache $(CACHE) --pillars $(abspath $(PILLARS)) $(if $(GEO),--geo $(abspath $(GEO)))

infrastructure:                  ## Infrastructure on atlas units: make infrastructure PILLARS=<atlas data/pillars> GEO=<atlas data/geo>
	$(PY) $(R)/pillars/build_infrastructure_units.py --cache $(CACHE) --pillars $(abspath $(PILLARS)) $(if $(GEO),--geo $(abspath $(GEO)))

research:                        ## Universities & Research (new pillar): make research PILLARS=<atlas data/pillars> GEO=<atlas data/geo>
	$(PY) $(R)/pillars/build_research.py --cache $(CACHE) --pillars $(abspath $(PILLARS)) $(if $(GEO),--geo $(abspath $(GEO)))
	$(PY) $(R)/pillars/validate_pillar.py --pillars $(abspath $(PILLARS))

regroup:                         ## the adopted pillar regroup (after the unit builds): make regroup PILLARS=<atlas data/pillars> GEO=<atlas data/geo>
	$(PY) $(R)/pillars/build_regroup.py --cache $(CACHE) --pillars $(abspath $(PILLARS)) $(if $(GEO),--geo $(abspath $(GEO)))
	for p in labor innovation infrastructure industrial energy public health; do $(PY) $(R)/pillars/validate_pillar.py --pillars $(abspath $(PILLARS)) --counties $(R)/pillars/regroup/$${p}_counties.json; done

professional:                    ## Professional Services (stage 2; after make regroup): make professional PILLARS=<atlas data/pillars> GEO=<atlas data/geo>
	$(PY) $(R)/pillars/build_professional.py --cache $(CACHE) --pillars $(abspath $(PILLARS)) $(if $(GEO),--geo $(abspath $(GEO)))
	$(PY) $(R)/pillars/validate_pillar.py --pillars $(abspath $(PILLARS)) --counties $(R)/pillars/professional_counties.json

tech:                            ## Technology & Information and the dissolution of Innovation & Venture (stage 3; after make professional and make finance): make tech PILLARS=<atlas data/pillars> GEO=<atlas data/geo>
	$(PY) $(R)/pillars/build_tech.py --cache $(CACHE) --pillars $(abspath $(PILLARS)) $(if $(GEO),--geo $(abspath $(GEO)))
	$(PY) $(R)/pillars/dissolve_innovation.py --pillars $(abspath $(PILLARS))
	$(PY) $(R)/pillars/apply_review_b.py --cache $(CACHE) --geo $(abspath $(if $(GEO),$(GEO),$(PILLARS)/../geo))
	$(PY) $(R)/pillars/apply_stage_c.py --cache $(CACHE) --geo $(abspath $(if $(GEO),$(GEO),$(PILLARS)/../geo))
	$(PY) $(R)/pillars/build_extraction.py --cache $(CACHE) --geo $(abspath $(if $(GEO),$(GEO),$(PILLARS)/../geo))
	$(PY) $(R)/pillars/apply_stage_e.py --cache $(CACHE)
	for p in tech; do $(PY) $(R)/pillars/validate_pillar.py --pillars $(abspath $(PILLARS)) --counties $(R)/pillars/$${p}_counties.json; done

fiscal:                          ## Public Finance context view (stage 6): Census of Governments 2022 finance, placed on counties, atlas units and subareas
	$(PY) $(R)/pillars/build_fiscal.py --cache $(CACHE)

mobility:                        ## Mobility & Land Use context view (stage 5; after make outcomes and the infrastructure build): make mobility PILLARS=<atlas data/pillars>
	$(PY) $(R)/pillars/build_mobility.py --cache $(CACHE) --pillars $(abspath $(PILLARS))

outcomes:                        ## Outcomes & Opportunity (after make atlas, which builds its components): make outcomes PILLARS=<atlas data/pillars>
	$(PY) $(R)/pillars/build_outcomes.py --cache $(CACHE) --pillars $(abspath $(PILLARS))

lists:                           ## where listed facilities lie in counties of 2+ blocks: make lists PILLARS=<atlas data/pillars>
	cd $(R)/atlas && $(PY) build_list_places.py --cache $(CACHE) --pillars $(abspath $(PILLARS))

geo:                             ## the atlas geography for every pillar: make geo PILLARS=<atlas data/pillars> OUT=<atlas data/geo>
	cd $(R)/atlas && $(PY) build_atlas_geo.py --pillars $(abspath $(PILLARS)) --out $(abspath $(OUT))/units.json --mapshaper $(MAPSHAPER)

inputs:                          ## re-pin every input read by the last build
	cd $(R)/pieces && $(PY) freeze_inputs.py --cache $(CACHE)

check:                           ## all checks, without rebuilding
	cd $(R)/pieces && $(PY) check_pieces.py --cache $(CACHE)
	cd $(R)/metros && $(PY) check_metros.py --cache $(CACHE)
	cd $(R)/atlas && $(PY) check_indicators.py --cache $(CACHE)

# ---- the published app (atlas_app/README.md) ----
app:                             ## assemble the published atlas into OUT: source, builder outputs (atlas_app/sources.csv), frozen files
	$(PY) atlas_app/build_app.py --out $(abspath $(OUT))

check-app:                       ## data checks over an assembled atlas: points, additivity, files, race, manifest
	$(PY) $(R)/check_app.py $(abspath $(OUT))

test:                            ## browser smoke tests over an assembled atlas, desktop and phone widths (needs Playwright)
	node tests/smoke.js $(abspath $(OUT))
	W=390 node tests/smoke.js $(abspath $(OUT))
