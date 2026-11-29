# Metro Economic Atlas: shell and Places view

Published at https://claude.ai/artifact/2dG4oEWsCRYNXv4BZvmQF3. This folder holds the files changed when the geography and indicators were folded into the atlas (2026-11-29, `docs/specs/layers.md`, Interface):

- `index.html`: the page, with the Places styles;
- `js/atlas.js`: the shell (pillar bar, routing, About), with the Places route;
- `js/places-view.js`: the Places view, ported from `regions/map.html`;
- `data/registry.json`: the atlas registry, with the Places entry.

The other modules (`js/cpi-map.js`, `js/pillar-view.js`, `js/regions-engine.js`) and the pillar data live only in the published atlas. `../atlas_v1/registry.json` is the registry before the fold.

The Places data (`data/places/`) is rebuilt from the build chain with `make places OUT=DIR` (`regions/atlas/build_atlas_places.py`) and republished alongside these files.
