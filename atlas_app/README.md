# Metro Economic Atlas: shell, shared geography, Metro Viewer

Published at https://claude.ai/artifact/2dG4oEWsCRYNXv4BZvmQF3. This folder holds the atlas files changed by the geography work (`docs/specs/layers.md`, Shared geography and Interface):

- `index.html`: the page, with the Metro Viewer styles;
- `js/atlas.js`: the shell: grouped pillar bar (Pillars and Context menus), routing, the Home landing page and About. Old `#places` links open the Metro Viewer; `#cpi-ledger`, `#cpi-metro-…` and `#cpi-company-…` open the Corporate Power company ledger;
- `js/cpi-map.js`: the Corporate Power company ledger map (companies, sectors, control flows, sites), loaded with its 2.3 MB of data only when opened;
- `js/atlas-geo.js`: the atlas geography shared by every pillar. County rows become atlas-unit rows (pieces of split counties by allocation key), rolled up to districts, subregions and metro areas;
- `js/pillar-view.js`: the pillar map for every pillar (Corporate Power included since 2026-12-01), with the atlas levels (metro areas, subregions, districts, atlas units) beside counties, CBSAs, divisions and CSAs. It loads a pillar's own files when it is opened and the others' county files in the background; links carry the view options after `!` (`m=` measure, `d=a|b` display, `w=` Composite weights);
- `js/metro-view.js`: the Metro Viewer (formerly Places). One metro area drilled down to subregions, districts, atlas units, subareas and community areas (loaded per metro from `data/places/communities/`), with the 66 indicators and every pillar's points;
- `data/registry.json`: the atlas registry.

The Regions engine (`js/regions-engine.js`) and the pillar data live only in the published atlas. `../atlas_v1/registry.json` is the registry before the fold.

Data, rebuilt from the build chain and republished alongside these files:
- `data/geo/units.json` and `data/geo/units-topo.json`: run `make geo PILLARS=<atlas data/pillars> OUT=<dir>` (`regions/atlas/build_atlas_geo.py`). It needs the pillars' county files, for their field lists.
- `data/places/`: run `make places OUT=<dir>` (`regions/atlas/build_atlas_places.py`).
