# Metro Economic Atlas: shell, shared geography, Metro Viewer

Published at https://claude.ai/artifact/2dG4oEWsCRYNXv4BZvmQF3. This folder holds the atlas files changed by the geography work (`docs/specs/layers.md`, Shared geography and Interface):

- `index.html`: the page, with the Metro Viewer styles;
- `js/atlas.js`: the shell (pillar bar, routing, About). Old `#places` links open the Metro Viewer;
- `js/atlas-geo.js`: the atlas geography shared by every pillar. County rows become atlas-unit rows (pieces of split counties by allocation key), rolled up to districts, subregions and metro areas;
- `js/pillar-view.js`: the pillar map. It gains the atlas levels (metro areas, subregions, districts, atlas units) beside counties, CBSAs, divisions and CSAs;
- `js/metro-view.js`: the Metro Viewer (formerly Places). One metro area drilled down to subregions, districts and atlas units, with the 46 indicators and every pillar's points;
- `data/registry.json`: the atlas registry.

The other modules (`js/cpi-map.js`, `js/regions-engine.js`) and the pillar data live only in the published atlas. `../atlas_v1/registry.json` is the registry before the fold.

Data, rebuilt from the build chain and republished alongside these files:
- `data/geo/units.json` and `data/geo/units-topo.json`: run `make geo PILLARS=<atlas data/pillars> OUT=<dir>` (`regions/atlas/build_atlas_geo.py`). It needs the pillars' county files, for their field lists.
- `data/places/`: run `make places OUT=<dir>` (`regions/atlas/build_atlas_places.py`).
